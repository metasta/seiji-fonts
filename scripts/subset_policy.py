"""A fixed Japanese partition policy, independent of any blog's current text."""
import json
from pathlib import Path

from fontTools.unicodedata import script
from build_subsets import core_codepoints, is_han_codepoint

PROFILE = 'split-v1'
DATA = Path(__file__).parent / 'data' / 'japanese-slices' / 'groups.json'


def core_additions(font):
    """Use a larger frequent-Han core for Mincho Regular's longer body text.

    Other faces retain the smaller mandatory core so short headings and UI do
    not pay for a large body-text core. This is a tradeoff, not a guarantee of
    smaller payload for every possible text. Selection uses upstream frequency
    groups, never text collected from the demo blog.
    """
    if font['name'].getDebugName(6) != 'SeijiMincho-Regular':
        return set()
    cmap = set(font.getBestCmap())
    mandatory = core_codepoints(font)
    result = set()
    for group in reversed(json.loads(DATA.read_text(encoding='utf-8'))):
        result.update(cp for cp in group if cp in cmap and cp not in mandatory and is_han_codepoint(cp))
        if len(result) >= 1536:
            break
    return result


def japanese_partitions(font):
    """Keep upstream Han groups; append unlisted Han and one whole Hangul group."""
    core = core_codepoints(font, core_additions(font))
    remaining = {cp for cp in font.getBestCmap() if is_han_codepoint(cp)} - core
    groups = json.loads(DATA.read_text(encoding='utf-8'))
    partitions = []
    for group in groups:
        points = remaining.intersection(group)
        remaining.difference_update(points)
        if points:
            partitions.append(points)
    # Newly added Han absent from the pinned data remain available, in stable
    # bounded chunks. Hangul stays together, including jamo and syllables.
    tail = sorted(remaining)
    partitions.extend(set(tail[n:n + 128]) for n in range(0, len(tail), 128))
    hangul = {cp for cp in font.getBestCmap() if script(chr(cp)) == 'Hang'} - core
    if hangul:
        partitions.append(hangul)
    return partitions
