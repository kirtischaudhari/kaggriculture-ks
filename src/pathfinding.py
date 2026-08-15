"""
src/pathfinding.py — Grid navigation, pathfinding algorithms, and distance metrics.
"""

from collections import deque
from typing import List, Tuple, Optional, Set
from .constants import BOARD_SIZE, SHED_TILES

Coord = Tuple[int, int]


def manhattan_distance(c1: Coord, c2: Coord) -> int:
    """Calculate Manhattan distance between two coordinates."""
    return abs(c1[0] - c2[0]) + abs(c1[1] - c2[1])


def get_direction_action(from_coord: Coord, to_coord: Coord) -> str:
    """Return NORTH, SOUTH, EAST, WEST or PASS to move from from_coord to to_coord."""
    fx, fy = from_coord
    tx, ty = to_coord
    if tx > fx:
        return "EAST"
    elif tx < fx:
        return "WEST"
    elif ty > fy:
        return "SOUTH"
    elif ty < fy:
        return "NORTH"
    return "PASS"


def get_neighbors(coord: Coord) -> List[Coord]:
    """Get valid 4-directional neighboring coordinates within board boundaries."""
    x, y = coord
    neighbors = []
    if x > 0:
        neighbors.append((x - 1, y))
    if x < BOARD_SIZE - 1:
        neighbors.append((x + 1, y))
    if y > 0:
        neighbors.append((x, y - 1))
    if y < BOARD_SIZE - 1:
        neighbors.append((x, y + 1))
    return neighbors


def find_path_bfs(start: Coord, target: Coord, obstacles: Optional[Set[Coord]] = None) -> List[str]:
    """
    Find shortest path of action directions from start to target using BFS.
    Note: In Kaggriculture, all tiles (including LOCKED and occupied tiles) are passable.
    Obstacles can be used if avoiding other workers.
    """
    if start == target:
        return []

    queue = deque([(start, [])])
    visited = {start}
    if obstacles:
        visited.update(obstacles)
        visited.discard(target)  # Target is allowed even if marked

    while queue:
        current, path = queue.popleft()
        if current == target:
            return path

        for neighbor in get_neighbors(current):
            if neighbor not in visited:
                visited.add(neighbor)
                action = get_direction_action(current, neighbor)
                queue.append((neighbor, path + [action]))

    # Fallback to simple Manhattan single step
    return [get_direction_action(start, target)]


def find_closest_shed_tile(from_coord: Coord) -> Coord:
    """Find the closest shed access tile (4,4), (5,4), (4,5), (5,5)."""
    return min(SHED_TILES, key=lambda s: manhattan_distance(from_coord, s))
