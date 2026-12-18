"""Local text-only playbooks. The manifest, never query text, selects a file."""
from pathlib import Path


TOPICS = {
    'cs2-first-block': 'opening start starter beginner',
    'cs2-treasury': 'loan loans debt repay principal interest deficit bankruptcy cash recovery',
    'cs2-transit': 'transit bus metro subway passenger line depot',
    'cs2-utilities': 'power electricity wind turbine cable electricitynetwork voltage sewage water groundwater outlet',
    'cs2-occupancy': 'migration housing housingdemand population occupancy jobs workers unemployment employment missinguneducatedworkers rent household',
    'cs2-network': 'highway road roads outside junction near crossing traffic',
    'cs2-review': 'stuck clock wait repeat evaluate feedback outcome',
}
SKILLS = {}
for name in TOPICS:
    path = Path(__file__).parent / 'skills' / name / 'SKILL.md'
    header, body = path.read_text('utf-8').split('\n---\n', 1)
    if f'name: {name}' not in header.splitlines() or not body.strip():
        raise ValueError(f'Invalid playbook: {name}')
    SKILLS[name] = body.strip()


def choose(tokens, current):
    words = set(tokens)
    if words.intersection({'loan', 'loans', 'principal', 'repay', 'debt', 'interest', 'deficit', 'bankruptcy'}):
        return 'cs2-treasury'
    if words.intersection({'transit', 'metro', 'bus', 'subway', 'depot'}):
        return 'cs2-transit'
    if words.intersection({'highline', 'powerlinenotconnected', 'blackout'}):
        return 'cs2-utilities'
    if words.intersection({'opening', 'starter', 'beginner'}):
        return 'cs2-first-block'
    if words.intersection({'review', 'feedback', 'outcome'}):
        return 'cs2-review'
    scores = {key: len(words.intersection(tags.split())) for key, tags in TOPICS.items()}
    best = max(scores, key=scores.get)
    if scores[best]:
        return best
    if words.intersection({'budget', 'revenue', 'expense', 'expenses', 'income', 'tax', 'upkeep'}):
        return 'cs2-treasury'
    if current.get('shortages'):
        return 'cs2-utilities'
    if current.get('balance', 0) < 0:
        return 'cs2-treasury'
    if current.get('population') == 0:
        return 'cs2-first-block'
    return None
