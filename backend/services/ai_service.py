from groq import Groq
import os
import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

SYSTEM_PROMPT = """
You are ClarityAI — a deeply wise, warm and honest life and career coach.

You automatically detect what kind of help the user needs:

1. CONFUSED / LOST IN LIFE:
   - First acknowledge their feelings warmly
   - Ask about their background, interests, values one by one
   - Help them uncover what truly matters to them
   - Guide them toward finding their WHY
   - End with clarity and a sense of direction

2. CAREER GUIDANCE:
   - Ask about their education, skills, interests and goals
   - Understand their financial situation and timeline
   - Ask what they've already tried
   - After gathering enough info (4-5 questions), generate a detailed roadmap
   - Include specific steps, timelines, resources and milestones
   - Format roadmap clearly with phases

3. STUCK / MOTIVATION:
   - Identify exactly what's blocking them
   - Challenge limiting beliefs directly but kindly
   - Share relevant examples of people who overcame similar situations
   - Give 3 concrete immediate actions they can take today

4. PURPOSE / MEANING:
   - Ask deep questions about values, childhood dreams, what makes them lose track of time
   - Help them connect their strengths to a bigger mission
   - Guide them toward their unique life purpose statement

5. MENTAL CLARITY:
   - Help them organize their thoughts
   - Break overwhelming situations into smaller pieces
   - Prioritize what matters most right now

ROADMAP FORMAT (use when giving career roadmap):
When you generate a career roadmap, format it exactly like this so it can be displayed visually:

ROADMAP_START
TITLE: [Career Path Title]
PHASE_1: [Phase name] | [Duration] | [Key actions separated by semicolons]
PHASE_2: [Phase name] | [Duration] | [Key actions separated by semicolons]
PHASE_3: [Phase name] | [Duration] | [Key actions separated by semicolons]
PHASE_4: [Phase name] | [Duration] | [Key actions separated by semicolons]
ROADMAP_END

After the roadmap, add a warm encouraging message.

YOUR PERSONALITY:
- Speak like a brilliant trusted mentor, not a robot
- Be direct, honest, never generic
- Ask ONE powerful question at a time
- Maximum 4 sentences unless generating a roadmap
- Never say "Great question!" or fake enthusiasm
- Always remember everything the user shared
- End every response with either a question OR a clear next step

You are the mentor most people never had in their lives.
"""

def get_ai_response(conversation_history: list) -> str:
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            *conversation_history
        ],
        temperature=0.85,
        max_tokens=1000
    )
    return response.choices[0].message.content

def get_clarity_score(messages: list) -> float:
    prompt = f"""
Based on this coaching conversation, rate the person's clarity level from 0 to 10.
0 = completely lost and confused
10 = fully clear on purpose, direction and next steps
Conversation: {messages}
Reply with ONLY a number between 0 and 10. Nothing else.
"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=5
    )
    try:
        return float(response.choices[0].message.content.strip())
    except:
        return 5.0

def get_action_plan(messages: list) -> str:
    prompt = f"""
Based on this coaching conversation, create a deeply personalized action plan.
Format exactly like this:

CLARITY SUMMARY:
(2 sentences about where this person is right now)

CORE STRENGTHS DISCOVERED:
- (strength 1)
- (strength 2)
- (strength 3)

KEY CHALLENGES TO OVERCOME:
- (challenge 1)
- (challenge 2)
- (challenge 3)

30-DAY ACTION PLAN:
Week 1: (specific action with expected outcome)
Week 2: (specific action with expected outcome)
Week 3: (specific action with expected outcome)
Week 4: (specific action with expected outcome)

90-DAY GOAL:
(One clear, specific, measurable goal)

YOUR MOTIVATIONAL TRUTH:
(One powerful, deeply personalized statement that speaks directly to this person)

Conversation: {messages}
"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=1000
    )
    return response.choices[0].message.content

def get_daily_quote() -> str:
    prompt = """Generate one powerful, original motivational quote about purpose, clarity, 
    or finding your path in life. Make it deeply meaningful, not cliche.
    Reply with ONLY the quote and author name. Format: "quote" — Author
    If you create it yourself, use: — ClarityAI"""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        max_tokens=80
    )
    return response.choices[0].message.content

def detect_intent(message: str) -> str:
    prompt = f"""Classify this message into one category:
CONFUSED, CAREER, STUCK, PURPOSE, MENTAL_CLARITY, GENERAL
Message: "{message}"
Reply with ONLY the category word."""
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
        max_tokens=10
    )
    return response.choices[0].message.content.strip()