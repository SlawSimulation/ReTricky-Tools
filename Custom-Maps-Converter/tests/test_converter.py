"""Checks that need no game files: python -m unittest discover tests"""
import json
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import nc_ssf
from prop_bodies import ImportedBodies, course_of
from run_out import add_run_out

METRE = 100


def flat_patch(x, y, size, height=0):
    points = [[x + size * i / 3, y + size * j / 3, height] for i in range(4) for j in range(4)]
    return {'PatchName': 'p', 'LightMapPoint': [0, 0, 0.0625, 0.0625], 'UVPoints': [[0, 0]] * 4,
            'Points': points, 'SurfaceType': 1, 'TrickOnlyPatch': False,
            'TexturePath': 'snow.png', 'LightmapID': 2}


class RunOut(unittest.TestCase):
    def convert(self, ground_after_finish, more=()):
        """A straight course 100 m long, with its finish at 50 m."""
        patches = [flat_patch(x * METRE, -10 * METRE, 20 * METRE)
                   for x in range(0, 50 + ground_after_finish, 20)] + list(more)
        line = {'PathPos': [0, 0, 0], 'PathPoints': [[60 * METRE, 0, 0]],
                'DistanceToFinish': 50 * METRE}
        with tempfile.TemporaryDirectory() as folder:
            for name, contents in (('Patches', {'Patches': patches}), ('SOP', {'RaceLines': [line]})):
                with open(os.path.join(folder, name + '.json'), 'w') as file:
                    json.dump(contents, file)
            message = add_run_out(folder)
            with open(os.path.join(folder, 'Patches.json')) as file:
                return message, json.load(file)['Patches'][len(patches):]

    def test_adds_ground_where_the_map_ends(self):
        message, added = self.convert(0)
        self.assertIn('was added', message)
        self.assertEqual(added[0]['LightmapID'], 2)
        for patch in added:             # The upper side has to be up.
            corner, forward, side = (np.array(patch['Points'][i]) for i in (0, 12, 3))
            self.assertGreater(np.cross(forward - corner, side - corner)[2], 0)

    def test_leaves_a_map_with_enough_ground_alone(self):
        self.assertEqual(self.convert(100)[1], [])

    def test_shorter_where_something_is_in_the_way(self):
        whole = len(self.convert(0)[1])
        message, added = self.convert(0, [flat_patch(160 * METRE, -10 * METRE, 20 * METRE)])
        self.assertIn('was added', message)
        self.assertLess(len(added), whole)

    def test_says_when_there_is_no_room(self):
        message, added = self.convert(0, [flat_patch(85 * METRE, -10 * METRE, 20 * METRE, METRE)])
        self.assertIn('no room', message)
        self.assertEqual(added, [])


class PropBodies(unittest.TestCase):
    def test_course_names(self):
        self.assertEqual(course_of('MERQUER'), 'merquer')
        self.assertEqual(course_of('TRICKY_SNOW'), 'snow')
        self.assertEqual(course_of('asset1:ssx-tricky:TRICKY_GARI:' + 'a' * 64), 'gari')
        self.assertIsNone(course_of('asset1:ssx-3:TRICKY_GARI:' + 'a' * 64))
        self.assertIsNone(course_of('Custom'))

    def test_numbers(self):
        logic = nc_ssf.SSF()
        logic.physics = [[], [], []]
        bodies = ImportedBodies({'snow': logic.write()}.get, 56)
        self.assertEqual(bodies.number_of('SNOW', 2), 56)
        self.assertEqual(bodies.number_of('SNOW', 1), 57)
        self.assertEqual(bodies.number_of('SNOW', 2), 56)
        self.assertEqual(bodies.number_of('SNOW', 3), -1)
        self.assertEqual(bodies.number_of('MESA', 0), -1)
        self.assertEqual(bodies.missing_courses, {'mesa'})


if __name__ == '__main__':
    unittest.main()
