"""Ground behind the finish line.

After the finish, the game waits until the riders have come to rest and only then shows
the results. If a map ends at its finish line, they fall for ever instead. Every course
on the disc has some ground there, and most have more than 60 m.

add_run_out() looks for a gap behind the finish line of an export. If there is one, it
adds a snowy run-out to the export's Patches.json: flat, with banks at the sides and
at the end, in the texture of the last piece of ground before it.

Everything is in the game's units: centimetres, with Z up.
"""
import json
import os

import numpy as np

METRE = 100.0

# What counts as enough ground behind the finish.
ENOUGH = 60 * METRE
LARGEST_GAP = 4 * METRE
LARGEST_STEP_UP = 4 * METRE      # Higher than this is a wall, which stops a rider too.
LARGEST_DROP = 40 * METRE
SAMPLE_EVERY = 1 * METRE

# The run-out.
PIECE_LENGTH = 20 * METRE
MOST_PIECES = 8
FEWEST_PIECES = 3
WIDTHS = (60 * METRE, 40 * METRE, 25 * METRE)
OVERLAP = 3 * METRE              # It starts below the last ground, not at its edge.
STEP_DOWN = 0.3 * METRE
SIDE_BANK_HEIGHT = 8 * METRE
END_BANK_HEIGHT = 20 * METRE
FREE_HEIGHT = 10 * METRE         # Kept clear above it.

RESET_SURFACE = 0                # Puts a rider back on the course.
SNOW_SURFACE = 1

SPLITS = 6                       # Triangles along each side of a patch, for finding the ground.


# ---- The ground of the map ----

def _bernstein(count):
    t = np.linspace(0, 1, count + 1)
    return np.stack([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3], 1)


class Ground:
    """The map's patches as triangles, to ask how high the ground is at a place."""

    def __init__(self, patches):
        points = np.array([p['Points'] for p in patches], float).reshape(-1, 4, 4, 3)
        weights = _bernstein(SPLITS)
        grid = np.einsum('ai,bj,pijk->pabk', weights, weights, points)

        a, b = grid[:, :-1, :-1], grid[:, 1:, :-1]
        c, d = grid[:, :-1, 1:], grid[:, 1:, 1:]
        halves = [np.stack([a, b, c], -2), np.stack([b, d, c], -2)]
        self.triangles = np.concatenate([h.reshape(-1, 3, 3) for h in halves])

        owner = np.repeat(np.arange(len(patches)), SPLITS * SPLITS)
        self.owner = np.concatenate([owner, owner])
        self.low = self.triangles.min(1)
        self.high = self.triangles.max(1)

    def heights(self, place):
        """All the ground above and below a place: a list of (height, patch)."""
        x, y = place[:2]
        near = np.where((self.low[:, 0] <= x) & (self.high[:, 0] >= x) &
                        (self.low[:, 1] <= y) & (self.high[:, 1] >= y))[0]
        found = []
        for i in near:
            a, b, c = self.triangles[i]
            area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(area) < 1e-6:
                continue            # Upright, so not something to stand on.
            v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / area
            w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
            if v >= -1e-6 and w >= -1e-6 and v + w <= 1 + 1e-6:
                found.append((a[2] + v * (b[2] - a[2]) + w * (c[2] - a[2]), int(self.owner[i])))
        return found

    def is_clear(self, low, high):
        """True if no triangle reaches into this box."""
        return not np.any(np.all((self.low <= high) & (self.high >= low), 1))


# ---- The finish line ----

class RaceLine:
    """Where the riders go: along the race line and, after its end, straight on."""

    def __init__(self, line):
        steps = [line['PathPos']] + [p[:3] for p in line['PathPoints']]
        points = np.cumsum(np.array(steps, float), 0)
        lengths = np.hypot(*np.diff(points, axis=0)[:, :2].T)
        kept = np.concatenate([[True], lengths > 0])
        self.points = points[kept]
        self.at = np.concatenate([[0], np.cumsum(lengths[lengths > 0])])
        self.finish = float(line['DistanceToFinish'])

    def place(self, distance):
        """The place this far after the finish (before it if negative), and the level direction."""
        along = max(0.0, self.finish + distance)
        i = min(int(np.searchsorted(self.at, along, 'right')) - 1, len(self.points) - 2)
        start, step = self.points[i], self.points[i + 1] - self.points[i]
        length = self.at[i + 1] - self.at[i]
        return start + step * ((along - self.at[i]) / length), step[:2] / length


def _floor(ground, place, height):
    """The ground a rider at this height would be on: (height, patch), 'wall' or None."""
    within = [g for g in ground.heights(place) if height - LARGEST_DROP <= g[0]]
    floors = [g for g in within if g[0] <= height + LARGEST_STEP_UP]
    if floors:
        return max(floors)
    return 'wall' if any(g[0] <= height + LARGEST_DROP for g in within) else None


def last_ground(ground, line):
    """Follows the ground from the finish. Returns the last piece before a gap as
    (distance, height, slope, patch), or None if there is enough ground or a wall."""
    seen = []                       # (distance, height, patch)
    height = line.place(0)[0][2]
    # From a little before the finish, for a map that ends right at it.
    for distance in np.arange(-20 * METRE, ENOUGH, SAMPLE_EVERY):
        floor = _floor(ground, line.place(distance)[0], height)
        if floor == 'wall' and distance > 0:
            return None
        if floor is not None and floor != 'wall':
            height = floor[0]
            seen.append((distance, height, floor[1]))
        elif distance > 0 and seen and distance - seen[-1][0] > LARGEST_GAP:
            break
    else:
        return None
    if not seen:
        return None

    distance, height, patch = seen[-1]
    before = [s for s in seen if distance - 5 * METRE <= s[0] < distance]
    slope = (height - before[0][1]) / (distance - before[0][0]) if before else 0.0
    return distance, height, float(np.clip(slope, -0.6, 0.1)), patch


# ---- The run-out ----

def _curve(start, start_slope, end, end_slope, length):
    """The four control heights of a curve between two heights."""
    return np.array([start, start + start_slope * length / 3, end - end_slope * length / 3, end])


def _profile(pieces, height, slope):
    """Control heights along the run-out: it levels out, then rises to the bank at its end."""
    level = height + slope * PIECE_LENGTH / 3
    curves = [_curve(height, slope, level, 0, PIECE_LENGTH)]
    for _ in range(pieces - 2):
        curves.append(_curve(level, 0, level, 0, PIECE_LENGTH))
    curves.append(_curve(level, 0, level + END_BANK_HEIGHT, 1.5, PIECE_LENGTH))
    return curves


def _columns(width):
    """The run-out from side to side: (from, to, control heights) of each piece."""
    half, bank = width / 2, width / 4
    rise = _curve(0, 0, SIDE_BANK_HEIGHT, 2 * SIDE_BANK_HEIGHT / bank, bank)
    flat = np.zeros(4)
    return [(-half, -half + bank, rise[::-1]), (-half + bank, 0, flat),
            (0, half - bank, flat), (half - bank, half, rise)]


def _piece(start, direction, row, along, column):
    """The 16 control points of one patch. Its upper side is up."""
    sideways = np.array([-direction[1], direction[0]])
    left, right, across = column
    points = []
    for i in range(4):
        forward = start[:2] + direction * (row + i / 3) * PIECE_LENGTH
        for j in range(4):
            place = forward + sideways * (left + (right - left) * j / 3)
            points.append([float(place[0]), float(place[1]), float(along[i] + across[j])])
    return points


def _build(ground, start, height, slope, direction):
    """The patches of the longest and widest run-out that fits: a list of control points."""
    for pieces in range(MOST_PIECES, FEWEST_PIECES - 1, -1):
        for width in WIDTHS:
            built = [_piece(start, direction, row, along, column)
                     for row, along in enumerate(_profile(pieces, height, slope))
                     for column in _columns(width)]
            if all(_fits(ground, points, start, direction) for points in built):
                return built, pieces * PIECE_LENGTH, width
    return None, 0, 0


def _fits(ground, points, start, direction):
    points = np.array(points)
    ahead = (points[:, :2] - start[:2]) @ direction
    if ahead.min() < PIECE_LENGTH / 2:
        return True                 # The first pieces touch the end of the map on purpose.
    low, high = points.min(0), points.max(0)
    return ground.is_clear(low - [0, 0, METRE], high + [0, 0, FREE_HEIGHT])


def add_run_out(export):
    """Adds the run-out to an unpacked export if it needs one. Returns what was done, as text."""
    race_path = os.path.join(export, 'SOP.json')
    if not os.path.exists(race_path):
        race_path = os.path.join(export, 'AIP.json')
    with open(race_path, encoding='utf-8-sig') as file:
        lines = json.load(file).get('RaceLines') or []
    if not lines:
        return 'behind the finish: not checked, because the map has no race line'

    patches_path = os.path.join(export, 'Patches.json')
    with open(patches_path, encoding='utf-8-sig') as file:
        document = json.load(file)
    patches = document['Patches']

    ground = Ground(patches)
    line = RaceLine(min(lines, key=lambda l: l.get('DistanceToFinish', 0)))
    end = last_ground(ground, line)
    if end is None:
        return 'behind the finish: the map has ground there, nothing added'

    distance, height, slope, patch = end
    place, direction = line.place(distance)
    start = place[:2] - direction * OVERLAP
    height -= slope * OVERLAP + STEP_DOWN
    built, length, width = _build(ground, start, height, slope, direction)
    if built is None:
        return ('behind the finish: the ground ends %d m after the line, and there is no room '
                'to add any. Give the map some ground there in Slopesmith'
                % max(0, round(distance / METRE)))

    like = patches[patch]
    for number, points in enumerate(built):
        surface = like['SurfaceType']
        patches.append({
            'PatchName': 'RunOut_%d' % number,
            'LightMapPoint': like['LightMapPoint'],
            'UVPoints': like['UVPoints'],
            'Points': points,
            'SurfaceType': SNOW_SURFACE if surface == RESET_SURFACE else surface,
            'TrickOnlyPatch': False,
            'TexturePath': like['TexturePath'],
            'LightmapID': like['LightmapID'],
        })
    with open(patches_path, 'w', encoding='utf-8') as file:
        json.dump(document, file)
    return ('behind the finish: the ground ended %d m after the line, so a run-out of '
            '%d x %d m was added' % (max(0, round(distance / METRE)), length / METRE, width / METRE))
