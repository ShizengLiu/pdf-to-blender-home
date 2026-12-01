"""Check installable metadata and local reference integrity without an agent API."""
import re
from pathlib import Path
import unittest
import yaml

ROOT=Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_agent_skills_metadata(self):
        text=(ROOT/'SKILL.md').read_text(encoding='utf-8')
        metadata=yaml.safe_load(text.split('---',2)[1])
        self.assertEqual(metadata['name'],'pdf-to-blender-home')
        self.assertLessEqual(len(metadata['description']),1024)
        self.assertTrue(metadata['description'])
        ui=yaml.safe_load((ROOT/'agents/openai.yaml').read_text(encoding='utf-8'))
        self.assertIn('$pdf-to-blender-home',ui['interface']['default_prompt'])

    def test_local_markdown_links_exist(self):
        for file in [ROOT/'SKILL.md',ROOT/'README.md',*list((ROOT/'docs').glob('*.md'))]:
            for link in re.findall(r'\]\(([^)]+)\)',file.read_text(encoding='utf-8')):
                if '://' not in link and not link.startswith('#'):
                    self.assertTrue((file.parent/link.split('#')[0]).exists(),f'{file.name}: {link}')
