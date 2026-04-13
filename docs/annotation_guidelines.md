# Annotation Guidelines

## Purpose

This annotation set labels query-implied support needs for a Search-as-Learning study. Annotate the support demand implied by the text of the query and any provided context. Do not infer hidden user traits, true knowledge state, or long-term intent beyond what the query itself supports.

## Unit of Annotation

- Annotate one `example_id` at a time.
- Use `query_text` as the primary signal.
- Use `context_text`, `clarification_question`, and `candidate_answers` only to disambiguate the query.
- If fields conflict, prefer the most direct reading of `query_text`.

## Global Rules

- Label the query-implied cognitive demand, not the user's actual mental state.
- Label the response policy implied by the query, not what a specific assistant persona would prefer.
- If a query could fit two labels, choose the lower-inference option supported by the text.
- Use `annotator_notes` only when a real ambiguity remains after applying the rules below.

## tasktype_gold

Labels:
- `fact-seeking`: The user mainly wants a specific fact, entity, date, definition, or direct answer.
- `transactional`: The user mainly wants to complete an action, procedure, or decision-oriented task.
- `learning-oriented`: The user mainly wants explanation, understanding, comparison, or conceptual guidance.

Positive examples:
- `fact-seeking`: "capital of peru", "when was CRISPR discovered"
- `transactional`: "renew passport online", "how to install printer driver"
- `learning-oriented`: "why inflation affects bond prices", "compare supervised and unsupervised learning"

Negative examples:
- Do not use `fact-seeking` for "how does photosynthesis work"; this asks for explanation, not a single fact.
- Do not use `transactional` for "best laptop for college"; this is decision support, not a discrete completion step.
- Do not use `learning-oriented` for "population of japan"; this is a direct fact request.

Boundary-case rule:
- If the query asks for steps to do something concrete, prefer `transactional`.
- If it asks to understand why, how, compare, or explain, prefer `learning-oriented`.
- If it asks for a single answerable item, prefer `fact-seeking`.

## ask_gold

Labels:
- `true`: A clarification question is warranted before giving a final answer.
- `false`: The query is specific enough that a direct answer can begin immediately.

Positive examples:
- `true`: "best running shoes", "python course", "cheap family vacation"
- `false`: "weather in london tomorrow", "define opportunity cost"

Negative examples:
- Do not mark `true` just because the topic is broad if the query already specifies the needed scope.
- Do not mark `false` when multiple materially different interpretations would change the best response.

Boundary-case rule:
- Mark `true` only when missing constraints would noticeably change the answer, recommendation, or procedure.

## learning_complexity_gold

Labels:
- `low`: A brief explanation or simple fact grounding is enough.
- `medium`: The response needs several linked concepts, examples, or moderate decomposition.
- `high`: The response needs multi-step reasoning, tradeoffs, or integration across multiple concepts.

Positive examples:
- `low`: "what is a deductible"
- `medium`: "how does a bill become law"
- `high`: "compare blockchain consensus mechanisms for enterprise use"

Negative examples:
- Do not mark `high` for a long query if the answer is still straightforward.
- Do not mark `low` when the query clearly asks for comparison, causal explanation, or synthesis.

Boundary-case rule:
- Base the label on explanation burden in the response, not surface query length alone.

## bloom_level_gold

Definition:
- Bloom level is the cognitive demand implied by the query, not the user's real competence.

Labels:
- `remember`: retrieve or recognize a fact
- `understand`: explain or summarize meaning
- `apply`: use knowledge in a concrete situation
- `analyze`: compare, differentiate, diagnose, or break down
- `evaluate`: judge options, justify a choice, or weigh tradeoffs
- `create`: generate, design, compose, or plan something new

Positive examples:
- `remember`: "who wrote frankenstein"
- `understand`: "explain net present value"
- `apply`: "use Bayes rule on this screening example"
- `analyze`: "difference between TCP and UDP for streaming"
- `evaluate`: "best database for a small fintech startup"
- `create`: "draft a lesson plan for teaching fractions"

Negative examples:
- Do not mark `evaluate` only because the query says "best" if the user actually wants simple facts.
- Do not mark `create` unless the query asks for a new artifact, plan, design, or composition.

Boundary-case rule:
- Choose the highest Bloom level clearly required by the query wording, but do not over-ascribe sophistication.

## support_policy_gold

Definition:
- This is the response policy implied by the query, not a claim about the user's identity or knowledge.

Labels:
- `direct_answer`: Give the answer directly with minimal setup.
- `clarify_first`: Ask a narrowing question before answering fully.
- `scaffolded_explanation`: Explain concepts stepwise with teaching support.
- `compare_and_explain`: Contrast alternatives and explain meaningful differences.
- `procedural_guidance`: Provide steps, instructions, or ordered actions.
- `decision_support`: Help the user choose among options using criteria or tradeoffs.

Positive examples:
- `direct_answer`: "capital of peru"
- `clarify_first`: "best laptop"
- `scaffolded_explanation`: "how does photosynthesis work"
- `compare_and_explain`: "difference between socialism and communism"
- `procedural_guidance`: "how to renew a passport"
- `decision_support`: "which health insurance plan should I choose"

Negative examples:
- Do not use `clarify_first` for specific fact queries that can already be answered well.
- Do not use `direct_answer` when the query is under-specified and multiple valid answers would diverge.
- Do not use `procedural_guidance` for conceptual explanation with no action goal.

Boundary-case rule:
- Choose the policy that would produce the most helpful first response to the query as written.

## response_depth_gold

Labels:
- `low`: A concise answer is sufficient.
- `medium`: A compact but explained response is needed.
- `high`: A detailed response with structure, examples, or tradeoffs is needed.

Positive examples:
- `low`: "GDP meaning"
- `medium`: "how does a mortgage work"
- `high`: "compare solar leasing versus buying for a household"

Negative examples:
- Do not mark `high` only because the domain is technical.
- Do not mark `low` when the query implies comparison, justification, or multi-step support.

Boundary-case rule:
- Judge the appropriate response depth for a strong first answer, not the maximum possible detail.

## Quick Resolution Rules

- If the query asks "what/when/who/where" and is specific, default toward `fact-seeking`, `ask_gold=false`, `direct_answer`, `response_depth=low`.
- If the query asks "how to" for a concrete task, default toward `transactional`, `procedural_guidance`, and at least `response_depth=medium`.
- If the query asks "why", "compare", "difference", or requests understanding, default toward `learning-oriented`, `scaffolded_explanation` or `compare_and_explain`.
- If the query asks for the "best" option and missing constraints matter, default toward `ask_gold=true` and often `decision_support`.
