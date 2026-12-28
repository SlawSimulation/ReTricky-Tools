"""The bodies of props that can be knocked over: their shape, size and weight.

A prop keeps the number of its body on the course it comes from, such as body 20 of
Merqury City. A custom map is built on Garibaldi, where that number is another body or
none. ImportedBodies reads the right one from its own course on the player's disc and
adds it to the map.
"""
import urllib.parse

import nc_ssf

COURSES = ('gari', 'mesa', 'elysium', 'snow', 'alaska', 'aloha', 'megaple', 'merquer', 'pipe',
           'untrack', 'trick')


def course_of(level):
    """The course's file name for a level as Slopesmith writes it: "MERQUER", "TRICKY_MERQUER" or
    "asset1:ssx-tricky:TRICKY_MERQUER:...". None if it is not a course of SSX Tricky."""
    if level.startswith(('asset1:', 'asset2:')):
        parts = [urllib.parse.unquote(part) for part in level.split(':')]
        if len(parts) < 3 or parts[1] != 'ssx-tricky':
            return None
        level = parts[2]
    course = level.lower().removeprefix('tricky_')
    return course if course in COURSES else None


class ImportedBodies:
    """Collects the bodies a map needs from other courses.

    read_logic(course) gives that course's .xsf, or None if its files are not there.
    first is the number the first added body gets: how many the map has already.
    """

    def __init__(self, read_logic, first):
        self.read_logic = read_logic
        self.first = first
        self.added = []
        self.missing_courses = set()
        self._courses = {}
        self._numbers = {}

    def number_of(self, level, body):
        """The body's number in the map, or -1 if it can't be had."""
        course = course_of(level)
        if course is None:
            return -1
        if (course, body) not in self._numbers:
            bodies = self._bodies_of(course)
            if not 0 <= body < len(bodies):
                return -1
            self._numbers[course, body] = self.first + len(self.added)
            self.added.append(bodies[body])
        return self._numbers[course, body]

    def _bodies_of(self, course):
        if course not in self._courses:
            logic = self.read_logic(course)
            if logic is None:
                self.missing_courses.add(course)
            self._courses[course] = nc_ssf.SSF(logic).physics if logic else []
        return self._courses[course]
