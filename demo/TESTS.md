## Test running

```bash
(.venv) boryspetriaiev@MacBook-Air-Borys mas-rd-course-final-project % pytest tests/ -v
============================================================================================= test session starts =============================================================================================
platform darwin -- Python 3.10.7, pytest-9.0.3, pluggy-1.6.0 -- /Users/boryspetriaiev/Desktop/mas-rd-course-final-project/.venv/bin/python3
cachedir: .pytest_cache
rootdir: /Users/boryspetriaiev/Desktop/mas-rd-course-final-project
configfile: pytest.ini
plugins: langsmith-0.8.0, asyncio-1.3.0, anyio-4.13.0
asyncio: mode=strict, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collected 12 items                                                                                                                                                                                            

tests/test_e2e.py::test_e2e_final_content_matches_brief PASSED                                                                                                                                          [  8%]
tests/test_e2e.py::test_e2e_pipeline_terminates_with_approved_content PASSED                                                                                                                            [ 16%]
tests/test_editor.py::test_editor_approves_good_content FAILED                                                                                                                                          [ 25%]
tests/test_editor.py::test_editor_rejects_bad_content PASSED                                                                                                                                            [ 33%]
tests/test_editor.py::test_editor_feedback_is_actionable FAILED                                                                                                                                         [ 41%]
tests/test_strategist.py::test_strategist_plan_matches_brief_tone_and_channel PASSED                                                                                                                    [ 50%]
tests/test_strategist.py::test_strategist_plan_has_specific_outline FAILED                                                                                                                              [ 58%]
tests/test_strategist.py::test_strategist_revision_incorporates_hitl_feedback PASSED                                                                                                                    [ 66%]
tests/test_writer.py::test_writer_covers_all_outline_points PASSED                                                                                                                                      [ 75%]
tests/test_writer.py::test_writer_uses_required_keywords PASSED                                                                                                                                         [ 83%]
tests/test_writer.py::test_writer_respects_brand_tone PASSED                                                                                                                                            [ 91%]
tests/test_writer.py::test_writer_revision_addresses_feedback FAILED                                                                                                                                    [100%]

================================================================================================== FAILURES ===================================================================================================
______________________________________________________________________________________ test_editor_approves_good_content ______________________________________________________________________________________

sample_brief = Brief(topic='How AI is transforming software development workflows', target_audience='CTOs and Engineering Managers at mid-size tech companies', channel='blog', tone='professional', word_count=800)
sample_content_plan = ContentPlan(outline=["Introduction: AI's impact on engineering velocity", 'Current bottlenecks in software development... not strategic ones'], target_audience='CTOs and Engineering Managers at mid-size tech companies', tone='professional')
good_draft = DraftContent(content='# How AI Is Transforming Software Development Workflows\n\nEngineering teams today face a produc....\n', word_count=810, keywords_used=['AI', 'software development', 'engineering productivity', 'automation', 'DevOps'])

    @pytest.mark.integration
    def test_editor_approves_good_content(
        sample_brief: Brief,
        sample_content_plan: ContentPlan,
        good_draft: DraftContent,
    ):
        """Editor must APPROVE high-quality content that meets all criteria."""
        feedback: EditFeedback = run_editor(
            draft=good_draft,
            content_plan=sample_content_plan,
            brief=sample_brief,
            session_id="test-editor-approve-good",
            iteration=0,
        )
    
        verdict = llm_judge(
            criteria=(
                "You are evaluating the EDITOR'S FEEDBACK about a high-quality blog post draft.\n\n"
                "The feedback PASSES if ALL of the following hold:\n"
                "1. All three scores (tone, accuracy, structure) are >= 0.70.\n"
                "2. If verdict is REVISION_NEEDED, the issues must be minor "
                "(e.g. unverified statistics) — NOT major tone violations or missing sections.\n"
                "3. The scores must be proportionate: a well-written, structured post "
                "with all sections covered deserves high scores even with minor accuracy questions."
            ),
            content_to_evaluate=(
                f"Verdict: {feedback.verdict}\n"
                f"Tone score: {feedback.tone_score:.2f}\n"
                f"Accuracy score: {feedback.accuracy_score:.2f}\n"
                f"Structure score: {feedback.structure_score:.2f}\n"
                f"Issues: {feedback.issues}"
            ),
            context=(
                "IMPORTANT: You are evaluating the EDITOR'S FEEDBACK (verdict + scores + issues), "
                "NOT the draft itself. The draft is a professional, data-driven blog post "
                "covering all 5 outline sections with keywords integrated."
            ),
        )
    
>       assert verdict.passed, (
            f"Editor incorrectly penalized good content.\n"
            f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
        )
E       AssertionError: Editor incorrectly penalized good content.
E         Score: 0.76
E         Reasoning: The verdict is REVISION_NEEDED, which indicates that there are issues present. While the tone (0.90), accuracy (0.70), and structure (0.80) scores are above 0.70, the issues listed include multiple claims that lack verifiable sources, which are significant in nature. This violates the criteria that state issues must be minor if the verdict is REVISION_NEEDED. Therefore, the content does not satisfy all evaluation criteria.
E       assert False
E        +  where False = JudgeVerdict(passed=False, score=0.76, reasoning='The verdict is REVISION_NEEDED, which indicates that there are issues present. While the tone (0.90), accuracy (0.70), and structure (0.80) scores are above 0.70, the issues listed include multiple claims that lack verifiable sources, which are significant in nature. This violates the criteria that state issues must be minor if the verdict is REVISION_NEEDED. Therefore, the content does not satisfy all evaluation criteria.').passed

tests/test_editor.py:53: AssertionError
-------------------------------------------------------------------------------------------- Captured stdout call ---------------------------------------------------------------------------------------------
Warning: langfuse not installed — monitoring disabled.
_____________________________________________________________________________________ test_editor_feedback_is_actionable ______________________________________________________________________________________

sample_brief = Brief(topic='How AI is transforming software development workflows', target_audience='CTOs and Engineering Managers at mid-size tech companies', channel='blog', tone='professional', word_count=800)
sample_content_plan = ContentPlan(outline=["Introduction: AI's impact on engineering velocity", 'Current bottlenecks in software development... not strategic ones'], target_audience='CTOs and Engineering Managers at mid-size tech companies', tone='professional')
bad_draft = DraftContent(content="# AI is Totally Revolutionizing Everything!!!\n\nHey guys, let me tell you about some pretty coo...conclusion, AI is great and you should use it immediately no questions asked.\n", word_count=105, keywords_used=['AI'])

    @pytest.mark.integration
    def test_editor_feedback_is_actionable(
        sample_brief: Brief,
        sample_content_plan: ContentPlan,
        bad_draft: DraftContent,
    ):
        """Editor issues must be specific and actionable, not vague."""
        feedback: EditFeedback = run_editor(
            draft=bad_draft,
            content_plan=sample_content_plan,
            brief=sample_brief,
            session_id="test-editor-actionable",
            iteration=0,
        )
    
        issues_str = "\n".join(f"  - {i}" for i in feedback.issues)
    
        verdict = llm_judge(
            criteria=(
                "Each issue in the list must be actionable — the writer must be able to fix it "
                "without asking clarifying questions. Evaluate each issue:\n\n"
                "PASS examples: 'Section 3 lacks any statistics — add at least one metric with source', "
                "'The word automation appears 7 times in 3 sentences — reduce repetition'\n\n"
                "FAIL examples: 'Improve tone', 'Add more data', 'Rewrite the conclusion'\n\n"
                "ALL issues must pass this test. Even one vague issue is a failure."
            ),
            content_to_evaluate=f"Editor issues:\n{issues_str}",
            context=(
                "IMPORTANT: You are evaluating ONLY the editor's issues list shown above. "
                "Judge whether each issue is specific and actionable. "
                "Do NOT evaluate the draft itself — only whether the issues are well-written."
            ),
        )
    
>       assert verdict.passed, (
            f"Editor issues are not specific/actionable.\n"
            f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
        )
E       AssertionError: Editor issues are not specific/actionable.
E         Score: 0.00
E         Reasoning: The issues list contains vague directives such as 'revise to summarize key points and emphasize the importance of thoughtful AI adoption' which does not provide specific, actionable steps. This fails the evaluation criteria as it does not allow the writer to address the issue without further clarification.
E       assert False
E        +  where False = JudgeVerdict(passed=False, score=0.0, reasoning="The issues list contains vague directives such as 'revise to summarize key points and emphasize the importance of thoughtful AI adoption' which does not provide specific, actionable steps. This fails the evaluation criteria as it does not allow the writer to address the issue without further clarification.").passed

tests/test_editor.py:150: AssertionError
-------------------------------------------------------------------------------------------- Captured stdout call ---------------------------------------------------------------------------------------------
Warning: langfuse not installed — monitoring disabled.
__________________________________________________________________________________ test_strategist_plan_has_specific_outline __________________________________________________________________________________

    @pytest.mark.integration
    def test_strategist_plan_has_specific_outline():
        """Outline items must be specific and actionable, not vague headings."""
        brief = Brief(
            topic="How to reduce deployment failures in CI/CD pipelines",
            target_audience="DevOps engineers and Site Reliability Engineers",
            channel="blog",
            tone="educational",
            word_count=900,
        )
    
        plan: ContentPlan = run_strategist(brief, session_id="test-strategist-outline")
    
        verdict = llm_judge(
            criteria=(
                "1. The outline must have at least 4 sections.\n"
                "2. Each outline item must be reasonably specific — 'Introduction' alone is NOT acceptable, "
                "but 'Introduction: overview of deployment failures' or 'Introduction: the cost of deployment failures in production' ARE both acceptable.\n"
                "3. The outline must cover both the problem (why deployments fail) AND solutions/practices.\n"
                "4. Keywords must include CI/CD-relevant terms (e.g., pipeline, rollback, canary, deployment).\n"
                "5. Key messages must provide actionable takeaways, not generic statements like 'testing is important'."
            ),
            content_to_evaluate=(
                f"Outline:\n" + "\n".join(f"  - {p}" for p in plan.outline)
                + f"\n\nKeywords: {', '.join(plan.keywords)}"
                + f"\n\nKey Messages:\n" + "\n".join(f"  - {m}" for m in plan.key_messages)
            ),
        )
    
>       assert verdict.passed, (
            f"Plan outline not specific enough.\n"
            f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
        )
E       AssertionError: Plan outline not specific enough.
E         Score: 0.60
E         Reasoning: The outline contains 7 sections, which exceeds the minimum requirement. However, while it covers both the problem and solutions, some sections are not specific enough. For example, 'Best Practices for Reducing Deployment Failures: Proven Strategies' lacks specificity about what those strategies are. Additionally, while the keywords are relevant, they do not include terms like 'rollback' or 'canary', which are essential for a comprehensive CI/CD discussion. The key messages are actionable but could be more specific in terms of practices or tools to implement.
E       assert False
E        +  where False = JudgeVerdict(passed=False, score=0.6, reasoning="The outline contains 7 sections, which exceeds the minimum requirement. However, while it covers both the problem and solutions, some sections are not specific enough. For example, 'Best Practices for Reducing Deployment Failures: Proven Strategies' lacks specificity about what those strategies are. Additionally, while the keywords are relevant, they do not include terms like 'rollback' or 'canary', which are essential for a comprehensive CI/CD discussion. The key messages are actionable but could be more specific in terms of practices or tools to implement.").passed

tests/test_strategist.py:81: AssertionError
-------------------------------------------------------------------------------------------- Captured stdout call ---------------------------------------------------------------------------------------------
Warning: langfuse not installed — monitoring disabled.
___________________________________________________________________________________ test_writer_revision_addresses_feedback ___________________________________________________________________________________

sample_brief = Brief(topic='How AI is transforming software development workflows', target_audience='CTOs and Engineering Managers at mid-size tech companies', channel='blog', tone='professional', word_count=800)
sample_content_plan = ContentPlan(outline=["Introduction: AI's impact on engineering velocity", 'Current bottlenecks in software development... not strategic ones'], target_audience='CTOs and Engineering Managers at mid-size tech companies', tone='professional')
good_draft = DraftContent(content='# How AI Is Transforming Software Development Workflows\n\nEngineering teams today face a produc....\n', word_count=810, keywords_used=['AI', 'software development', 'engineering productivity', 'automation', 'DevOps'])

    @pytest.mark.integration
    def test_writer_revision_addresses_feedback(
        sample_brief: Brief,
        sample_content_plan: ContentPlan,
        good_draft: DraftContent,
    ):
        """On revision, Writer must fix the specific issues raised by Editor feedback."""
        feedback = EditFeedback(
            verdict="REVISION_NEEDED",
            issues=[
                "Section 3 lacks any specific data or statistics — add at least one metric with source.",
                "The conclusion is only one sentence; expand it to summarize all key messages.",
                "The word 'automation' appears 7 times in section 2 — reduce repetition.",
            ],
            tone_score=0.82,
            accuracy_score=0.65,
            structure_score=0.70,
        )
    
        revised: DraftContent = run_writer(
            content_plan=sample_content_plan,
            brief=sample_brief,
            session_id="test-writer-revision",
            iteration=1,
            previous_draft=good_draft,
            edit_feedback=feedback,
        )
    
        issues_str = "\n".join(f"  - {issue}" for issue in feedback.issues)
    
        verdict = llm_judge(
            criteria=(
                "The revised draft must address ALL of the following editor issues:\n"
                f"{issues_str}\n\n"
                "For each issue: confirm the revision contains concrete evidence of fixing it. "
                "Partial fixes are failures."
            ),
            content_to_evaluate=revised.content,
            context="This is a revision of a previous draft based on specific editor feedback.",
        )
    
>       assert verdict.passed, (
            f"Revision did not address editor feedback.\n"
            f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
        )
E       AssertionError: Revision did not address editor feedback.
E         Score: 0.60
E         Reasoning: The revision partially addresses the editor's feedback but fails to fully comply with all criteria. Section 3 includes specific data from a 2023 survey, which addresses the need for metrics. However, the conclusion remains too brief and does not summarize all key messages effectively. Additionally, the word 'automation' is still used multiple times in Section 2, indicating that the repetition issue has not been adequately resolved.
E       assert False
E        +  where False = JudgeVerdict(passed=False, score=0.6, reasoning="The revision partially addresses the editor's feedback but fails to fully comply with all criteria. Section 3 includes specific data from a 2023 survey, which addresses the need for metrics. However, the conclusion remains too brief and does not summarize all key messages effectively. Additionally, the word 'automation' is still used multiple times in Section 2, indicating that the repetition issue has not been adequately resolved.").passed

tests/test_writer.py:141: AssertionError
-------------------------------------------------------------------------------------------- Captured stdout call ---------------------------------------------------------------------------------------------
Warning: langfuse not installed — monitoring disabled.
============================================================================================== warnings summary ===============================================================================================
tests/test_e2e.py::test_e2e_final_content_matches_brief
  <frozen importlib._bootstrap>:241: DeprecationWarning: builtin type SwigPyPacked has no __module__ attribute

tests/test_e2e.py::test_e2e_final_content_matches_brief
  <frozen importlib._bootstrap>:241: DeprecationWarning: builtin type SwigPyObject has no __module__ attribute

tests/test_e2e.py::test_e2e_final_content_matches_brief
  <frozen importlib._bootstrap>:241: DeprecationWarning: builtin type swigvarlink has no __module__ attribute

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================================================================================== short test summary info ===========================================================================================
FAILED tests/test_editor.py::test_editor_approves_good_content - AssertionError: Editor incorrectly penalized good content.
FAILED tests/test_editor.py::test_editor_feedback_is_actionable - AssertionError: Editor issues are not specific/actionable.
FAILED tests/test_strategist.py::test_strategist_plan_has_specific_outline - AssertionError: Plan outline not specific enough.
FAILED tests/test_writer.py::test_writer_revision_addresses_feedback - AssertionError: Revision did not address editor feedback.
============================================================================= 4 failed, 8 passed, 3 warnings in 937.75s (0:15:37) =============================================================================
```
