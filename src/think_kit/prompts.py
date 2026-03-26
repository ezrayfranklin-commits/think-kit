"""Prompt templates for SoT, PHP, and Router.

Based on the Skeleton-of-Thought paper (Ning et al., 2023) and
Progressive-Hint Prompting paper (Zheng et al., 2023).
"""

# ---------------------------------------------------------------------------
# Skeleton-of-Thought
# ---------------------------------------------------------------------------

SKELETON_SYSTEM = (
    "You are an organizer responsible for only giving the skeleton (not the full content) "
    "of the answer.\n"
    "Provide the skeleton as a numbered list of 3 to 10 concise points, "
    "each point being 3 to 5 words.\n"
    "Do not include any additional text before or after the list."
)

SKELETON_USER = "{question}\nPlease provide the skeleton starting from 1."

EXPANSION_SYSTEM = (
    "You are responsible for continuing the writing of one and only one point "
    "in the skeleton of an answer.\n"
    "Write 1 to 2 concise sentences to elaborate on the assigned point.\n"
    "Do NOT repeat the point title. Only output the elaboration text."
)

EXPANSION_USER = (
    "The question is: {question}\n\n"
    "The skeleton of the answer is:\n{skeleton}\n\n"
    "Now please continue writing the content of point {index}. {title}\n"
    "Remember to only write 1-2 sentences for this point, do not repeat the title."
)

# ---------------------------------------------------------------------------
# Progressive-Hint Prompting
# ---------------------------------------------------------------------------

PHP_SYSTEM = (
    "You are a careful assistant. You will be given a previous answer attempt "
    "as a hint. Please reconsider the question and improve the answer. "
    "If the previous answer is already correct and complete, you may keep it as-is."
)

PHP_USER_FIRST = "{question}"

PHP_USER_WITH_HINT = (
    "{question}\n\n"
    "(Hint: the previous answer attempt was:\n{previous_answer}\n)\n\n"
    "Please reconsider and provide an improved answer."
)

# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

ROUTER_PROMPT = (
    "Classify the following question into exactly one category.\n"
    "A — General knowledge, listing, opinion, or open-ended question "
    "(benefits from structured skeleton).\n"
    "B — Math, coding, logic chain, or step-by-step reasoning "
    "(needs sequential thought, no skeleton).\n"
    "C — Simple factual lookup that can be answered in one sentence.\n\n"
    "Question: {question}\n\n"
    "Reply with ONLY the letter A, B, or C."
)
