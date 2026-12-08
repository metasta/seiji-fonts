"""A fixed Japanese partition policy, independent of any blog's current text."""
import json
from pathlib import Path

from fontTools.unicodedata import script
from build_subsets import core_codepoints, is_han_codepoint

PROFILE = 'split-v1'
DATA = Path(__file__).parent / 'data' / 'japanese-slices' / 'groups.json'


def japanese_partitions(font):
    """Use the same upstream Han groups for every family and weight."""
    core = core_codepoints(font)
    remaining = {cp for cp in font.getBestCmap() if is_han_codepoint(cp)} - core
    groups = json.loads(DATA.read_text(encoding='utf-8'))
    partitions = []
    for group in groups:
        points = remaining.intersection(group)
        remaining.difference_update(points)
        if points:
            partitions.append(points)
    # Keep newly added Han available even if the pinned data does not list them.
    if remaining:
        partitions.append(remaining)
    # Hangul stays together, including jamo and syllables.
    hangul = {cp for cp in font.getBestCmap() if script(chr(cp)) == 'Hang'} - core
    if hangul:
        partitions.append(hangul)
    return partitions
