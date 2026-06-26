import os
import json
import requests
from typing import Dict, Any, List

# BIP39 English wordlist (2048 words) — first 120 most common for local fuzzy matching fallback
BIP39_COMMON = [
    "abandon","ability","able","about","above","absent","absorb","abstract","absurd","abuse",
    "access","accident","account","accuse","achieve","acid","acoustic","acquire","across","act",
    "action","actor","actress","actual","adapt","add","addict","address","adjust","admit",
    "adult","advance","advice","aerobic","affair","afford","afraid","again","age","agent",
    "agree","ahead","aim","air","airport","aisle","alarm","album","alcohol","alert",
    "alien","all","alley","allow","almost","alone","alpha","already","also","alter",
    "always","amateur","amazing","among","amount","amused","analyst","anchor","ancient","anger",
    "angle","angry","animal","ankle","announce","annual","another","answer","antenna","antique",
    "anxiety","any","apart","apology","appear","apple","approve","april","arch","arctic",
    "area","arena","argue","arm","armed","armor","army","around","arrange","arrest",
    "arrive","arrow","art","artefact","artist","artwork","ask","aspect","assault","asset",
    "assist","assume","asthma","athlete","atom","attack","attend","attitude","attract","auction",
]

def levenshtein(s1: str, s2: str) -> int:
    if len(s1) < len(s2):
        return levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        curr = [i + 1]
        for j, c2 in enumerate(s2):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (c1 != c2)))
        prev = curr
    return prev[-1]

def fuzzy_match_bip39(fragment: str, top_n: int = 8) -> List[str]:
    scored = [(w, levenshtein(fragment.lower(), w)) for w in BIP39_COMMON]
    scored.sort(key=lambda x: x[1])
    return [w for w, _ in scored[:top_n]]


class LLMClient:
    def __init__(self):
        self.api_key = os.environ.get("GROQ_API_KEY", "")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY environment variable is not set")
        self.url = "https://api.groq.com/openai/v1/chat/completions"

    def _call(self, prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": "You are a precise JSON-only responder. Output valid JSON with no markdown fences or commentary."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 2048,
        }
        res = requests.post(self.url, headers=headers, json=data, timeout=30)
        res.raise_for_status()

        content = res.json()["choices"][0]["message"]["content"].strip()
        # Strip markdown fences if model wraps them
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        return content.strip()

    def expand_seed_hints(self, missing_count: int, hints: str, known_words: List[str] = None) -> List[List[str]]:
        context = ""
        if known_words:
            context = f"\nThe user's known words (in order) are: {', '.join(known_words)}. Use these for contextual guessing of adjacent words."

        prompt = f"""You are an expert BIP39 seed phrase recovery analyst.
The user is missing {missing_count} words from their BIP39 seed phrase.
Memory hints: "{hints}"
{context}
Return a JSON object with key "candidates" containing exactly {missing_count} arrays.
Each array = one missing slot, containing 8-12 likely BIP39 English words ranked by probability.
Consider:
- Phonetic similarity to hints
- Common BIP39 word frequency
- Adjacent-word patterns in real seed phrases
- Edit-distance matching for misspellings"""

        raw = self._call(prompt)
        obj = json.loads(raw)
        return obj["candidates"]

    def generate_hashcat_rules(self, hints: str) -> Dict[str, Any]:
        prompt = f"""You are an expert password-cracking analyst building Hashcat attack configurations.
User's password memory hints: "{hints}"

Return a JSON object with exactly two keys:
1. "base_words": array of 10-15 root candidate strings derived from hints
2. "rules": array of 15-25 Hashcat rule strings covering: leetspeak (sa@, se3, so0), casing (c, u, t), appends ($1, $!, $2024), prepends (^!, ^#), truncation (]), duplication (d), reversal (r)

Be aggressive with mutations — cover years 2015-2026, common separators (_-.), and keyboard-walk patterns."""

        raw = self._call(prompt)
        return json.loads(raw)
