"""Shared by build_world_transitions.py and build_world_interactions.py: placed objects by map,
logic groups, registry citations and small number helpers. Reads only; nothing here writes game data."""
import json
from pathlib import Path

from romfs_extract import scene_files

REPO = Path(__file__).resolve().parent.parent
BUILD_ID = 'E0F3CCFAF50065AE4EA01EB5AEB13B1A45DA3348'


def r3(v):
    """Rounded to 3 decimals, without negative zero; lists element by element."""
    return [r3(x) for x in v] if isinstance(v, (list, tuple)) else round(float(v), 3) + 0.0


def is_mq(name): return '_MQ' in name


class World:
    """Every placed object by map (scene file name without _Static/_Dynamic) and placement ID."""

    def __init__(self, scenes):
        self.maps, self.groups, self.rails, self.group_ids, self.excluded = {}, [], [], {}, []
        for scene, root in scenes:
            if is_mq(scene): self.excluded.append(scene); continue
            name, _, part = scene.rpartition('_')
            objects = self.maps.setdefault(name, {})
            for a in root.get('Actors') or []:
                if a['Hash'] in objects: raise ValueError(f'placement ID {a["Hash"]} twice in {name}')
                objects[a['Hash']] = {**a, 'part': part}
            for g in root.get('AiGroups') or []:
                self.group_ids.setdefault(name, set()).add(g.get('Hash'))
                self.groups.append((name, g.get('Logic', '').rsplit('/', 1)[-1].split('.')[0], [x.get('Reference') for x in g.get('References') or []]))
            for x in root.get('Rails') or []: self.rails.append((name, x))

    def of(self, *actors):
        for m in sorted(self.maps):
            for i, a in sorted(self.maps[m].items()):
                if a['Gyaml'] in actors: yield m, i, a

    def linked(self, m, a):
        """(objects this one links to, IDs of links that lead nowhere in this map)."""
        ids = [l['Dst'] for l in a.get('Links') or []]
        return [self.maps[m][i] for i in ids if i in self.maps[m]], [i for i in ids if i not in self.maps[m]]


def world(romfs): return World(scene_files(romfs))


def sources(citations, note):
    rows = {r['citation']: r for r in json.loads((REPO / 'data' / 'source-registry.json').read_text(encoding='utf-8'))['rows']}
    return [{'citation': c, 'project': rows[c]['project'], 'commit': rows[c]['commit'], 'path': rows[c]['path'], 'use': note[c]} for c in citations]


def write(path, value):
    """One record per line inside top-level lists, so diffs stay readable and files stay small."""
    dump = lambda v: json.dumps(v, ensure_ascii=False)
    parts = []
    for k, v in value.items():
        body = '[\n' + ',\n'.join('  ' + dump(x) for x in v) + '\n ]' if isinstance(v, list) and v and isinstance(v[0], dict) else dump(v)
        parts.append(f' {dump(k)}: {body}')
    Path(path).write_text('{\n' + ',\n'.join(parts) + '\n}\n', encoding='utf-8', newline='\n')
