"""Local, rule-based hashtag generator (Bangla and English). No paid APIs.

Hashtags are chosen only from a curated keyword table that matches terms
actually present in the headline, so no random tags are produced.
The headline itself is never modified.
"""
import re
from typing import List

# (keywords present in headline, hashtag). Bangla and English variants.
TOPIC_RULES = [
    (["সড়ক দুর্ঘটনা", "সড়কে", "দুর্ঘটনা", "বাস", "ট্রাক", "মহাসড়ক"], "#সড়কদুর্ঘটনা"),
    (["আগুন", "অগ্নিকাণ্ড", "অগ্নিকান্ড"], "#অগ্নিকাণ্ড"),
    (["ভূমিকম্প"], "#ভূমিকম্প"),
    (["ধর্ষণ", "যাবজ্জীবন", "কারাদণ্ড", "আদালত", "রায়"], "#বিচার"),
    (["ককটেল", "বিস্ফোরক", "অস্ত্র"], "#নিরাপত্তা"),
    (["নির্বাচন", "ইউপি", "ভোট", "প্রার্থী"], "#নির্বাচন"),
    (["বিএনপি"], "#বিএনপি"),
    (["আওয়ামী লীগ"], "#আওয়ামীলীগ"),
    (["ছাত্রলীগ"], "#ছাত্রলীগ"),
    (["শিক্ষা", "বিশ্ববিদ্যালয়", "প্রকল্প"], "#শিক্ষা"),
    (["স্বাস্থ্য", "হাসপাতাল"], "#স্বাস্থ্য"),
    (["ক্রিকেট", "ফুটবল", "খেলা"], "#খেলাধুলা"),
    (["অর্থনীতি", "বাজেট", "ডলার"], "#অর্থনীতি"),
    (["সাংবাদিক"], "#সাংবাদিক"),
    (["শিশু"], "#শিশু"),
]

# Place names → tag. Only added when the place appears in the headline.
LOCATION_RULES = [
    ("ঢাকা", "#ঢাকা"),
    ("ময়মনসিংহ", "#ময়মনসিংহ"),
    ("ফরিদপুর", "#ফরিদপুর"),
    ("গোপালগঞ্জ", "#গোপালগঞ্জ"),
    ("ঝিনাইদহ", "#ঝিনাইদহ"),
    ("নওগাঁ", "#নওগাঁ"),
    ("ত্রিশাল", "#ত্রিশাল"),
    ("কাশ্মীর", "#কাশ্মীর"),
    ("বাংলাদেশ", "#বাংলাদেশ"),
]

GENERIC_FALLBACK_TAGS = ["#বাংলাদেশ", "#সংবাদ", "#দৈনিকঅধিকার"]
MIN_TAGS = 3
MAX_TAGS = 6


def generate_hashtags(headline: str) -> List[str]:
    """Return 3–6 relevant hashtags for a Bangla/English headline."""
    text = " ".join(headline.split())
    tags: List[str] = []

    def add(tag: str) -> None:
        if tag not in tags and len(tags) < MAX_TAGS:
            tags.append(tag)

    for keywords, tag in TOPIC_RULES:
        if any(kw in text for kw in keywords):
            add(tag)

    for place, tag in LOCATION_RULES:
        if place in text:
            add(tag)

    # Fill to the minimum with a generic, always-relevant tag only if needed.
    for generic in GENERIC_FALLBACK_TAGS:
        if len(tags) >= MIN_TAGS:
            break
        add(generic)
    return tags[:MAX_TAGS]


def format_hashtags(tags: List[str]) -> str:
    return " ".join(tags)
