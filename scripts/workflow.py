#!/usr/bin/env python3
"""PDF intake, reviewed scene validation, overlays, and isolated Blender delivery."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile
from contextlib import contextmanager

KIT = Path(__file__).resolve().parents[1]
KINDS = {'box', 'cabinet', 'bed', 'chair', 'sofa', 'table', 'rug', 'plant',
         'toilet', 'basin', 'lamp', 'stairs'}
MATERIALS = {'WALL', 'WHITE', 'OAK', 'WALNUT', 'STONE', 'FABRIC', 'LINEN',
             'BEDDING', 'CLAY', 'OLIVE', 'BRASS', 'BLACK', 'GLASS', 'MIRROR',
             'LEAF', 'LEAF2', 'SOIL', 'TILE', 'GROUT', 'PAPER', 'EMIT', 'SCREEN'}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def print_status(message, flush=False):
    """Keep Unicode paths usable even when a redirected Windows console is ANSI."""
    encoding = getattr(sys.stdout, 'encoding', None) or 'utf-8'
    safe = message.encode(encoding, errors='backslashreplace').decode(encoding)
    print(safe, flush=flush)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def intake(pdf, project):
    import pdfplumber
    if project.exists():
        raise ValueError('Project already exists; use a new directory to preserve previous versions')
    if not pdf.is_file() or pdf.suffix.lower() != '.pdf':
        raise ValueError('Input must be an existing PDF file')
    project.mkdir(parents=True)
    (project / 'input').mkdir()
    source = project / 'input/plan.pdf'
    shutil.copy2(pdf, source)
    refs = project / 'reference'
    refs.mkdir()
    manifest = {'version': 1, 'original_name': pdf.name, 'sha256': digest(source), 'pages': []}
    with pdfplumber.open(source) as document:
        for number, page in enumerate(document.pages, 1):
            stem = f'page-{number:03}'
            image = page.to_image(resolution=120).original
            image.save(refs / (stem + '.png'))
            text = page.extract_text() or ''
            (refs / (stem + '.txt')).write_text(text, encoding='utf-8')
            vectors = {key: page.objects.get(key, []) for key in ('line', 'rect', 'curve')}
            write_json(refs / (stem + '-vectors.json'), vectors)
            count = sum(map(len, vectors.values()))
            manifest['pages'].append({'page': number, 'width_pt': page.width,
                'height_pt': page.height, 'rotation': page.rotation, 'image_size': list(image.size),
                'vector_objects': count, 'embedded_images': len(page.images),
                'text_characters': len(text), 'mode': 'vector-review' if count else 'visual-trace',
                'preview': 'reference/' + stem + '.png'})
    write_json(project / 'source.json', manifest)
    scene = json.loads((KIT / 'assets/scene.json').read_text(encoding='utf-8'))
    scene['source_sha256'] = manifest['sha256']
    write_json(project / 'scene.json', scene)
    print_status(json.dumps({'project': str(project), 'pages': len(manifest['pages']),
        'next': 'Inspect reference PNGs; calibrate and populate scene.json; create overlay'}, ensure_ascii=False))


def numeric(value):
    return isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value)


def vector(value, length):
    return isinstance(value, list) and len(value) == length and all(numeric(x) for x in value)


def polygon(points):
    if not isinstance(points, list) or len(points) < 3 or not all(vector(p, 2) for p in points):
        return False
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a, b in zip(points, points[1:]+points[:1]))) > .00001


def validation(scene, source, require_ready=True):
    errors = []
    def check(ok, message):
        if not ok:
            errors.append(message)
        return ok
    check(scene.get('version') == 1 and scene.get('units') == 'metres', 'Set version=1 and units=metres explicitly')
    check(scene.get('source_sha256') == source['sha256'], 'Scene SHA-256 does not match the current PDF')
    review = scene.get('review', {})
    if require_ready:
        check(review.get('status') == 'ready' and bool(review.get('notes')), 'Complete plan and overlay review, and record review.notes')
        check(not review.get('unresolved'), 'Critical dimensions or drawing ambiguities remain unresolved')
    floors = scene.get('floors', [])
    check(bool(floors), 'No floors have been identified')
    ids = [f.get('id') for f in floors]
    check(len(set(ids)) == len(ids), 'Floor IDs must be unique')
    seen = set()
    for f in floors:
        fid = f.get('id', '')
        check(isinstance(fid, str) and fid and all(c.isalnum() or c in '-_' for c in fid), 'Floor IDs may contain letters, digits, hyphens and underscores only')
        check(numeric(f.get('elevation')), f'{fid}: Missing floor elevation')
        check(numeric(f.get('height')) and .5 < f['height'] < 20, f'{fid}: Invalid or missing clear height')
        cal = f.get('calibration', {})
        pts = cal.get('pdf_points')
        length = cal.get('length_m')
        check(isinstance(cal.get('page'), int) and 1 <= cal['page'] <= len(source['pages']), f'{fid}: Invalid PDF page number')
        check(isinstance(pts, list) and len(pts) == 2 and all(vector(p, 2) for p in pts)
              and math.dist(*pts) > 1 and numeric(length) and length > .1, f'{fid}: Missing valid dimension calibration')
        check(bool(cal.get('evidence')), f'{fid}: Missing calibration evidence')
        check(vector(cal.get('origin'), 2), f'{fid}: Missing PDF coordinate origin')
        x, y = cal.get('x_axis'), cal.get('y_axis')
        check(vector(x, 2) and vector(y, 2) and abs(math.hypot(*x)-1) < .001
              and abs(math.hypot(*y)-1) < .001 and abs(sum(a*b for a,b in zip(x,y))) < .001,
              f'{fid}: PDF-to-model axes must be orthogonal unit vectors')
        check(bool(f.get('slabs')), f'{fid}: Missing slab outline')
        for slab in f.get('slabs', []) + f.get('ceilings', []):
            check(polygon(slab.get('outline')), f'{fid}: Invalid slab or ceiling polygon')
            check(slab.get('material', 'OAK') in MATERIALS, f'{fid}: Unknown slab material')
        for wall in f.get('walls', []):
            wid = wall.get('id')
            check(isinstance(wid, str) and wid and (fid, wid) not in seen, f'{fid}: Missing or duplicate wall ID')
            seen.add((fid, wid))
            if 'polygon' in wall:
                check(polygon(wall['polygon']), f'{fid}/{wid}: Invalid wall polygon')
                check(not wall.get('openings'), f'{fid}/{wid}: Polygon walls cannot define segment openings; split the geometry')
                low, high = wall.get('z0', 0), wall.get('z1', f.get('height', 0))
                check(numeric(low) and numeric(high) and 0 <= low < high, f'{fid}/{wid}: Invalid wall height range')
            else:
                ends = vector(wall.get('start'), 2) and vector(wall.get('end'), 2)
                check(ends and math.dist(wall['start'], wall['end']) > .01, f'{fid}/{wid}: Invalid wall segment')
                check(numeric(wall.get('thickness')) and .01 <= wall['thickness'] <= 2, f'{fid}/{wid}: Invalid wall thickness')
                intervals = []
                for op in wall.get('openings', []):
                    valid = all(numeric(op.get(k)) for k in ('offset', 'width', 'sill', 'head'))
                    if not check(valid, f'{fid}/{wid}: Opening requires offset/width/sill/head'):
                        continue
                    check(op.get('kind') in ('window', 'door', 'empty'), f'{fid}/{wid}: Unknown opening kind')
                    check(op['width'] > .05 and op['offset'] >= 0 and ends and op['offset']+op['width'] <= math.dist(wall['start'], wall['end'])+.001, f'{fid}/{wid}: Opening exceeds wall length')
                    check(0 <= op['sill'] < op['head'] <= f.get('height', 0), f'{fid}/{wid}: Opening exceeds clear height')
                    intervals.append((op['offset'], op['offset']+op['width']))
                intervals.sort()
                check(all(a[1] <= b[0]+.001 for a,b in zip(intervals, intervals[1:])), f'{fid}/{wid}: Wall openings overlap')
        for item in f.get('items', []):
            iid = item.get('id')
            check(isinstance(iid, str) and iid and (fid, iid) not in seen, f'{fid}: Missing or duplicate item ID')
            seen.add((fid, iid))
            check(item.get('kind') in KINDS, f'{fid}/{iid}: Unsupported item kind')
            check(vector(item.get('position'), 3), f'{fid}/{iid}: Item position must be [x,y,z]')
            check(vector(item.get('size'), 3) and all(v > 0 for v in item['size']), f'{fid}/{iid}: Item size must contain three positive numbers')
            check(numeric(item.get('rotation_deg', 0)), f'{fid}/{iid}: Invalid rotation angle')
            check(item.get('material', 'OAK') in MATERIALS, f'{fid}/{iid}: Unknown material')
            check(all(v in ids for v in item.get('visible_on', [])), f'{fid}/{iid}: visible_on references an unknown floor')
    elevations = [f.get('elevation') for f in floors]
    check(len(set(elevations)) == len(elevations), 'Separate floors must not share an elevation')
    for camera in scene.get('cameras', []):
        check(camera.get('floor') in ids, 'Camera references an unknown floor')
        check(vector(camera.get('position'), 3) and vector(camera.get('target'), 3)
              and math.dist(camera['position'], camera['target']) > .01, 'Invalid camera position or target')
    return errors


def load_project(project, ready=True):
    source = json.loads((project / 'source.json').read_text(encoding='utf-8'))
    if digest(project / 'input/plan.pdf') != source['sha256']:
        raise ValueError('Input PDF has changed; create a new project instead of reusing stale geometry')
    scene = json.loads((project / 'scene.json').read_text(encoding='utf-8'))
    errors = validation(scene, source, ready)
    if errors:
        raise ValueError('\n'.join(errors))
    return scene, source


def overlay(project):
    from PIL import Image, ImageDraw
    scene, source = load_project(project, ready=False)
    out = project / 'overlays'
    out.mkdir(exist_ok=True)
    for floor in scene['floors']:
        c = floor['calibration']
        pg = source['pages'][c['page']-1]
        scale = math.dist(*c['pdf_points']) / c['length_m']
        im = Image.open(project / pg['preview']).convert('RGBA')
        layer = Image.new('RGBA', im.size)
        draw = ImageDraw.Draw(layer)
        def point(p):
            return tuple((c['origin'][i]+scale*(p[0]*c['x_axis'][i]+p[1]*c['y_axis'][i])) * im.size[i] / pg[['width_pt','height_pt'][i]] for i in range(2))
        for slab in floor['slabs']:
            points = list(map(point, slab['outline']))
            draw.line(points+[points[0]], fill=(20,180,90,220), width=3)
        for wall in floor.get('walls', []):
            if 'polygon' in wall:
                draw.polygon(list(map(point,wall['polygon'])), fill=(230,60,35,110))
            else:
                draw.line([point(wall['start']),point(wall['end'])], fill=(230,60,35,160), width=max(2,round(wall['thickness']*scale*im.width/pg['width_pt'])))
                dx,dy = (wall['end'][i]-wall['start'][i] for i in range(2))
                distance=math.hypot(dx,dy)
                for op in wall.get('openings', []):
                    points=[point([wall['start'][0]+dx*s/distance,wall['start'][1]+dy*s/distance]) for s in (op['offset'],op['offset']+op['width'])]
                    draw.line(points,fill=(30,130,255,240),width=4)
        for item in floor.get('items', []):
            x,y,_=item['position'];w,d,_=item['size'];r=math.radians(item.get('rotation_deg',0))
            corners=[point([x+a*math.cos(r)-b*math.sin(r),y+a*math.sin(r)+b*math.cos(r)]) for a,b in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]]
            draw.line(corners+[corners[0]],fill=(85,60,190,220),width=2)
        Image.alpha_composite(im,layer).convert('RGB').save(out/(floor['id']+'.png'))
    print_status('Overlays written: '+str(out))


@contextmanager
def project_lock(project):
    """OS-owned locks release on process exit; no stale PID-file cleanup needed."""
    with (project / '.build.lock').open('a+b') as stream:
        if stream.tell() == 0:
            stream.write(b'0'); stream.flush()
        stream.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError('Another build is already running for this project') from error
        try:
            yield
        finally:
            if os.name == 'nt':
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def find_blender(value=None):
    candidates = [value] if value else [os.environ.get('BLENDER'), 'blender']
    if not value and sys.platform == 'darwin':
        candidates.append('/Applications/Blender.app/Contents/MacOS/Blender')
    if not value and os.name == 'nt':
        base = Path(os.environ.get('PROGRAMFILES', 'C:/Program Files')) / 'Blender Foundation'
        candidates.extend(str(p) for p in sorted(base.glob('Blender*/blender.exe'), reverse=True))
    for candidate in candidates:
        if candidate and shutil.which(candidate):
            return shutil.which(candidate)
    raise ValueError('Blender not found; pass --blender or set BLENDER to its executable path')


def doctor(blender=None):
    import platform
    from importlib.metadata import version, PackageNotFoundError
    report = {'platform': platform.platform(), 'python': sys.version.split()[0], 'dependencies': {}}
    for name in ('pdfplumber', 'Pillow', 'pypdfium2'):
        try: report['dependencies'][name] = version(name)
        except PackageNotFoundError: report['dependencies'][name] = 'missing'
    try: report['blender'] = find_blender(blender)
    except ValueError: report['blender'] = None
    report['ready'] = bool(report['blender']) and 'missing' not in report['dependencies'].values()
    print_status(json.dumps(report, indent=2))
    return report['ready']


def build(project, blender, quality, device='auto'):
    scene, source = load_project(project)
    executable = find_blender(blender)
    with project_lock(project):
        builds = project / 'builds'
        builds.mkdir(exist_ok=True)
        index = max([int(p.name) for p in builds.iterdir() if p.is_dir() and p.name.isdigit()] or [0])+1
        out = builds / f'{index:03}'
        out.mkdir()
        shutil.copy2(project/'scene.json',out/'scene.json')
        shutil.copytree(KIT/'scripts',out/'reproduce',ignore=shutil.ignore_patterns('__pycache__'))
        command = [executable,'-b','--python-exit-code','1','--python',str(out/'reproduce/build_scene.py'),
                   '--','--scene',str(out/'scene.json'),'--out',str(out),'--quality',quality,'--device',device]
        print_status('Starting Blender; log: '+str(out/'build.log'),flush=True)
        with (out/'build.log').open('w', encoding='utf-8') as log:
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError('Blender build failed; inspect '+str(out/'build.log'))
        audit=json.loads((out/'audit.json').read_text(encoding='utf-8'))
        if not audit['passed']:
            raise RuntimeError('Model audit failed')
        from PIL import Image
        images=sorted((out/'renders').glob('*.png'))
        if len(images) != len(scene['floors'])*2+len(scene.get('cameras',[])):
            raise RuntimeError('Render set is incomplete')
        for path in images:
            with Image.open(path) as im:im.verify()
        shutil.copy2(project/'input/plan.pdf',out/'input-plan.pdf')
        shutil.copy2(project/'source.json',out/'source.json')
        label='Final render' if quality=='final' else 'Low-sample preview'
        notes=f"# {scene['title']}\n\nQuality: {label}\n\nmodel.blend contains all floors and opens at the first-floor cutaway. floor-*.blend opens each level directly.\nToggle floor and Roof collections in the Outliner; lights and cameras are under Environment.\n\n## Assumptions\n\n"+'\n'.join('- '+s for s in scene.get('assumptions',[]))
        notes+='\n\n## Plan review\n\n'+'\n'.join('- '+s for s in scene['review']['notes'])
        notes+='\n\n## Reproduce\n\nRun from this directory:\n\n```sh\nblender -b --python-exit-code 1 --python reproduce/build_scene.py -- --scene scene.json --out rerender --quality final\n```\n\nDimensions are in metres. This is a visualization model, not a construction certification.\n'
        (out/'VIEWING.md').write_text(notes, encoding='utf-8')
        files=sorted(p for p in out.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        entries=[{'path':str(p.relative_to(out)),'sha256':digest(p),'bytes':p.stat().st_size} for p in files]
        write_json(out/'manifest.json',{'quality':quality,'source_sha256':source['sha256'],'files':entries})
        archive=out/'delivery.zip'
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
            for path in files+[out/'manifest.json']:z.write(path,path.relative_to(out))
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None:raise RuntimeError('ZIP CRC validation failed')
            for row in entries:
                if hashlib.sha256(z.read(row['path'])).hexdigest()!=row['sha256']:raise RuntimeError('ZIP content validation failed')
        write_json(project/'latest.json',{'delivery':str(out.relative_to(project)),'quality':quality,'passed':True})
        print_status('Delivery completed: '+str(out),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    diagnostic=sub.add_parser('doctor')
    diagnostic.add_argument('--blender')
    for action in ('init','validate','overlay','build'):
        command=sub.add_parser(action)
        command.add_argument('--project',type=Path,required=True)
        if action=='init':command.add_argument('pdf',type=Path)
        if action=='build':
            command.add_argument('--blender')
            command.add_argument('--quality',choices=['preview','final'],default='preview')
            command.add_argument('--device', choices=['auto','cpu'], default='auto')
    args=parser.parse_args()
    if args.action=='doctor':
        parser.exit(0 if doctor(args.blender) else 1)
    project=args.project.resolve()
    try:
        if args.action=='init':intake(args.pdf.resolve(),project)
        elif args.action=='validate':load_project(project);print('Scene input validation passed')
        elif args.action=='overlay':overlay(project)
        else:build(project,args.blender,args.quality,args.device)
    except (ValueError,RuntimeError,FileNotFoundError) as e:
        parser.exit(1,str(e)+'\n')


if __name__=='__main__':main()
