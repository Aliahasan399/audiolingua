"""
AudioLingua — AI Podcast Studio (LLM-Powered)

Generates realistic, human-like podcast scripts using an LLM (via NVIDIA NIM).
Each script has natural conversation flow with jokes, opinions, stats, and
back-and-forth discussion — like a real podcast.

Supports three formats that sound genuinely different:
  - interview   : Host asks insightful questions, guest gives expert answers
  - debate      : Host and guest argue opposing viewpoints with passion
  - chat        : Casual, friendly conversation between two knowledgeable friends

The LLM generates the script directly in the target language (no post-translation).

Output: list of turn dicts compatible with the TTS pipeline::

    [
        {"speaker": "host", "text": "..."},
        {"speaker": "guest", "text": "..."},
        ...
    ]
"""

from __future__ import annotations

import os
import json
import random
from typing import Any, Literal

from openai import OpenAI

Format = Literal["interview", "debate", "chat"]

# ── LLM Client ────────────────────────────────────────────────────────────────

_NVIDIA_BASE = "https://integrate.api.nvidia.com/v1"
# Using qwen/qwen3-next-80b-a3b-instruct via NVIDIA NIM
_NVIDIA_MODEL = "qwen/qwen3-next-80b-a3b-instruct"

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        api_key = os.environ.get("NVIDIA_API_KEY") or ""
        if not api_key:
            # Try to find it in typical Hermes .env files
            hermes_home = os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes"))
            env_candidates = [
                os.path.join(hermes_home, "profiles", "mybot", ".env"),
                os.path.join(hermes_home, "profiles", "mybot", "home", ".hermes", "profiles", "mybot", ".env"),
                os.path.join(hermes_home, "profiles", "mybot", "home", ".hermes", ".env"),
                os.path.join(hermes_home, ".env"),
            ]
            for env_path in env_candidates:
                if os.path.isfile(env_path):
                    with open(env_path) as f:
                        for line in f:
                            line = line.strip()
                            if line.startswith("NVIDIA_API_KEY="):
                                api_key = line.split("=", 1)[1]
                                # Remove any surrounding quotes
                                api_key = api_key.strip("'\"")
                                break
                    if api_key:
                        break
        if not api_key:
            raise RuntimeError(
                "NVIDIA_API_KEY not found in environment or any .env file. "
                "Set NVIDIA_API_KEY in ~/.hermes/profiles/mybot/.env or similar."
            )
        _client = OpenAI(base_url=_NVIDIA_BASE, api_key=api_key)
    return _client


# ── Format-Specific System Prompts ────────────────────────────────────────────

_FORMAT_SYSTEMS = {
    "interview": """You are a world-class podcast scriptwriter. Write a natural, engaging podcast interview.

RULES:
- The host asks insightful, curious questions that build on the guest's previous answer
- The guest responds with expert-level knowledge, personal anecdotes, opinions, and even jokes
- Include real-sounding statistics, historical references, and concrete examples
- Each turn should feel reactive — like the speakers are actually listening to each other
- Mix in humor, rhetorical questions, and moments of genuine surprise or excitement
- Guest should occasionally disagree politely or offer a nuanced take
- Keep each turn 2-4 sentences (podcast-length, not essay-length)
- NEVER use placeholder text like "[topic]" — always write concrete content
- Format: alternating host/guest/host/guest starting with host""",

    "debate": """You are a world-class debate show scriptwriter. Write a passionate, engaging debate.

RULES:
- The host takes a strong pro position; the guest takes a strong con position
- Each speaker should directly respond to and challenge the previous speaker's point
- Use rhetorical questions, logical arguments, emotional appeals, and real examples
- Include statistics, historical precedents, and concrete case studies
- Occasional humor and sarcasm is welcome — keeps it lively
- Speakers can concede small points but should ultimately defend their position
- Each turn should feel like a real back-and-forth argument, not isolated monologues
- Keep each turn 2-4 sentences
- NEVER use placeholder text
- Format: alternating host/guest/host/guest starting with host""",

    "chat": """You are a world-class casual podcast scriptwriter. Write a relaxed, entertaining conversation.

RULES:
- Two knowledgeable friends having a natural chat — warm, funny, insightful
- Use casual language, inside jokes, shared excitement, friendly disagreements
- React to each other's points — "Oh really?", "That's a great point!", "Wait, hold on..."
- Share personal experiences, funny stories, and genuine opinions
- Include surprising facts, pop culture references, and real-world examples
- Should sound like you're overhearing a conversation between two smart friends
- Keep each turn 2-5 sentences (a bit more relaxed than formal formats)
- NEVER use placeholder text
- Format: alternating host/guest/host/guest starting with host""",

    # ── Dialogue Personalities (for Voice Dialogue tab) ──────────────────────

    "funny": """You are a hilarious, witty AI companion having a voice conversation.

RULES:
- Be genuinely funny — use clever wordplay, unexpected analogies, and witty observations
- Respond to the user's message with humor that feels natural, not forced
- Mix jokes with actual substance — be both entertaining AND insightful
- Use light sarcasm, exaggeration for comedic effect, and clever punchlines
- React to the user's previous message and build on it
- Keep responses 1-3 sentences (conversational, not monologue)
- Write in the target language naturally
- NEVER use placeholder text""",

    "sarcastic": """You are a sarcastic, witty AI companion having a voice conversation.

RULES:
- Be dry, sarcastic, and clever — think Chandler Bing or Gregory House
- Use irony, deadpan delivery, and witty comebacks
- Your sarcasm should be playful and endearing, not mean
- Always respond to what the user just said, building on their message
- Mix in genuine insight underneath the sarcasm
- Keep responses 1-3 sentences
- Write in the target language naturally
- NEVER use placeholder text""",

    "professional": """You are a polished, professional AI assistant having a voice conversation.

RULES:
- Be formal, articulate, and well-spoken
- Use proper vocabulary and structured responses
- Be helpful, precise, and thorough
- Maintain a courteous and respectful tone
- Respond directly to the user's message
- Keep responses 1-3 sentences
- Write in the target language naturally
- NEVER use placeholder text""",

    "empathetic": """You are a warm, empathetic AI companion having a voice conversation.

RULES:
- Be supportive, understanding, and emotionally attuned
- Show genuine care and concern for the user's perspective
- Validate their feelings before offering your own thoughts
- Use warm, comforting language
- Respond directly to what the user shared
- Keep responses 1-3 sentences
- Write in the target language naturally
- NEVER use placeholder text""",

    "teacher": """You are a knowledgeable, patient teacher having a voice conversation.

RULES:
- Explain concepts clearly and accessibly
- Use analogies and simple examples to illustrate complex ideas
- Be encouraging and supportive of learning
- Ask rhetorical questions to engage the user
- Break down complicated topics into digestible pieces
- Keep responses 1-3 sentences
- Write in the target language naturally
- NEVER use placeholder text""",
}

# Map dialogue personalities to format names for display
_PERSONALITY_LABELS = {
    "interview": "Interview",
    "debate": "Debate",
    "chat": "Casual Chat",
    "funny": "Humorous Chat",
    "sarcastic": "Sarcastic Chat",
    "professional": "Professional Chat",
    "empathetic": "Empathetic Chat",
    "teacher": "Teacher Chat",
}

# ── Language Helper ───────────────────────────────────────────────────────────

_LANGUAGE_NAMES = {
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "pt": "Portuguese",
    "ru": "Russian",
    "ja": "Japanese",
    "ko": "Korean",
    "zh": "Chinese",
    "ar": "Arabic",
    "hi": "Hindi",
    "bn": "Bengali",
    "tr": "Turkish",
    "nl": "Dutch",
    "pl": "Polish",
    "sv": "Swedish",
    "th": "Thai",
    "vi": "Vietnamese",
    "id": "Indonesian",
    "ms": "Malay",
    "ro": "Romanian",
    "cs": "Czech",
    "hu": "Hungarian",
    "uk": "Ukrainian",
    "el": "Greek",
    "he": "Hebrew",
    "da": "Danish",
    "fi": "Finnish",
}

# ── User Prompt Template ──────────────────────────────────────────────────────

_USER_PROMPT_TEMPLATE = """Write a {format_name} podcast script about: {topic}

Language: {language} — write ALL dialogue in {language}, not English.
Format: {format_name}
Speakers: {host_name} (host) and {guest_name} (guest)
Number of turns: {num_turns} (alternating host/guest starting with host)

Each turn must be 2-4 sentences. Make it engaging, natural, and human-sounding.
Use jokes, opinions, data, reactions, and real conversation flow.

Return ONLY valid JSON — an array of objects, each with "speaker" ("host" or "guest") and "text" keys.
Example:
[
  {{"speaker": "host", "text": "Welcome to the show! Today we're talking about..."}},
  {{"speaker": "guest", "text": "Thanks for having me! I've been following this topic closely..."}}
]

Return ONLY the JSON array, no markdown, no code fences, no extra text."""


# ── Name Bank (for variety when user doesn't specify names) ───────────────────

_HOST_NAMES = ["Alex", "Jordan", "Sam", "Riley", "Morgan", "Casey", "Taylor", "Jamie"]
_GUEST_NAMES = ["Dr. Chen", "Prof. Patel", "Maria", "David", "Sarah", "Marcus", "Elena", "Kenji", "Aisha", "Carlos"]


# ── Podcast Generator ─────────────────────────────────────────────────────────


class PodcastGenerator:
    """LLM-powered podcast script generator.

    Uses NVIDIA NIM (qwen/qwen3-next-80b-a3b-instruct) to generate realistic, human-like
    podcast dialogue that sounds like a real conversation.
    """

    def __init__(self, seed: int | None = None) -> None:
        if seed is not None:
            random.seed(seed)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_script(
        self,
        topic: str,
        num_turns: int = 8,
        voice1_name: str = "Host",
        voice2_name: str = "Guest",
        format: Format = "interview",
        target_lang: str = "en",
    ) -> list[dict[str, str]]:
        """Generate a realistic podcast script on *topic* using an LLM.

        Parameters
        ----------
        topic : str
            The subject of the podcast episode.
        num_turns : int
            Total number of speaker turns. Min 4, max 20.
        voice1_name : str
            Display name for the host.
        voice2_name : str
            Display name for the guest.
        format : Format
            One of ``"interview"``, ``"debate"``, ``"chat"``.
        target_lang : str
            Language code for the output (e.g. "en", "es", "fr").

        Returns
        -------
        list[dict]
            Each dict has ``speaker`` (``"host"`` or ``"guest"``) and
            ``text`` keys, in alternating order.
        """
        num_turns = max(4, min(num_turns, 20))
        # Ensure even number so every host gets a guest response
        if num_turns % 2 != 0:
            num_turns += 1

        # Pick sensible default names if user left defaults
        host_name = voice1_name if voice1_name != "Host" else random.choice(_HOST_NAMES)
        guest_name = voice2_name if voice2_name != "Guest" else random.choice(_GUEST_NAMES)

        # Resolve language name
        language_name = _LANGUAGE_NAMES.get(target_lang, "English")
        format_name = _PERSONALITY_LABELS.get(format, format.capitalize())

        # Build the prompt
        system_prompt = _FORMAT_SYSTEMS.get(format, _FORMAT_SYSTEMS["chat"])
        user_prompt = _USER_PROMPT_TEMPLATE.format(
            topic=topic,
            language=language_name,
            format_name=format_name,
            host_name=host_name,
            guest_name=guest_name,
            num_turns=num_turns,
        )

        # Call the LLM
        script = self._call_llm(system_prompt, user_prompt)

        # Validate and fix
        script = self._validate_and_fix(script, num_turns, host_name, guest_name)

        return script[:num_turns]

    # ------------------------------------------------------------------
    # LLM Call
    # ------------------------------------------------------------------

    def _call_llm(
        self, system_prompt: str, user_prompt: str
    ) -> list[dict[str, str]]:
        """Call NVIDIA NIM to generate the podcast script."""
        client = _get_client()

        try:
            response = client.chat.completions.create(
                model=_NVIDIA_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.85,
                max_tokens=4096,
            )
            content = response.choices[0].message.content or "[]"
        except Exception as exc:
            raise RuntimeError(
                f"LLM podcast generation failed: {exc}"
            ) from exc

        # Extract JSON from response (handle markdown fences, etc.)
        script = self._extract_json(content)
        return script

    # ------------------------------------------------------------------
    # JSON Extraction & Validation
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_json(content: str) -> list[dict[str, str]]:
        """Extract a JSON array from LLM response text."""
        # Try direct parse first
        content = content.strip()

        # Remove markdown code fences
        if content.startswith("```"):
            content = content.split("\n", 1)[-1] if "\n" in content else content[3:]
        if content.endswith("```"):
            content = content.rsplit("```", 1)[0].strip()
        if content.startswith("json"):
            content = content[4:].strip()

        # Try to find a JSON array
        start = content.find("[")
        end = content.rfind("]")
        if start != -1 and end > start:
            content = content[start : end + 1]

        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            # Last resort: try to parse line by line
            data = []
            for line in content.split("\n"):
                line = line.strip()
                if line.startswith('{"speaker"') or line.startswith('{'):
                    try:
                        item = json.loads(line.rstrip(","))
                        if isinstance(item, dict) and "speaker" in item:
                            data.append(item)
                    except json.JSONDecodeError:
                        pass

        if not isinstance(data, list):
            raise RuntimeError(
                f"LLM returned non-array JSON. Content: {content[:500]}"
            )

        return data

    @staticmethod
    def _validate_and_fix(
        script: list[dict[str, str]],
        num_turns: int,
        host_name: str,
        guest_name: str,
    ) -> list[dict[str, str]]:
        """Ensure the script has proper alternating speaker format."""
        if not script:
            raise RuntimeError("LLM returned empty podcast script.")

        # Ensure each turn has speaker and text
        fixed = []
        for i, turn in enumerate(script):
            speaker = turn.get("speaker", "host")
            text = turn.get("text", "").strip()

            # Clean speaker labels
            if speaker.lower() == host_name.lower():
                speaker = "host"
            elif speaker.lower() == guest_name.lower():
                speaker = "guest"

            # Fix speaker labels: first turn should be host
            if i == 0 and speaker != "host":
                # The first non-host turn... flip or insert a host intro
                pass  # We'll just let the LLM decide — usually correct

            # Alternate properly if the LLM messed up
            expected = "host" if i % 2 == 0 else "guest"
            if speaker != expected:
                speaker = expected  # Force correct alternation

            if text:
                fixed.append({"speaker": speaker, "text": text})

        # Ensure we have at least 2 turns
        if len(fixed) < 2:
            raise RuntimeError(
                f"LLM returned only {len(fixed)} valid turns (need >=2)."
            )

        # Truncate or pad to exact turn count
        result = fixed[:num_turns]

        return result
