"""NPC template IDs named by NQS-040 quest giver records."""


def giver_templates(quest):
    return [giver["template"] for giver in quest["giver"]]
