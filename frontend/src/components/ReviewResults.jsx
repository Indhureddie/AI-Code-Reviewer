import { useState } from "react";
import { explainIssue } from "../api/client";

function formatRuleName(rule) {
    return rule.replaceAll("_", " ");
}

export default function ReviewResults({ review }) {
    const [explainingIssueId, setExplainingIssueId] = useState(null);
    const [localIssues, setLocalIssues] = useState(review?.issues || []);

    if (!review) {
        return (
            <section className="card empty-card">
                <h3>No review selected</h3>
                <p className="muted">
                    Paste or upload Python code above and click <strong>Analyze Code</strong>, or
                    pick a past review from the history sidebar.
                </p>
            </section>
        );
    }

    const {
        filename,
        review_id: reviewId,
        language,
        summary,
        issues,
        created_at: createdAt,
    } = review;

    const displayedIssues = localIssues.length > 0 ? localIssues : issues;

    async function handleExplain(issueId) {
        setExplainingIssueId(issueId);

        try {
            const response = await explainIssue(issueId);

            setLocalIssues((previous) =>
                previous.map((issue) =>
                    issue.id === issueId
                        ? {
                            ...issue,
                            ai_explanation: response.ai_explanation,
                        }
                        : issue
                )
            );
        } catch (error) {
            alert(`AI explanation failed: ${error.message}`);
        } finally {
            setExplainingIssueId(null);
        }
    }

    return (
        <section className="card">
            <div className="card-header">
                <div>
                    <h2>
                        Review Report: <span className="mono">{filename}</span>
                    </h2>

                    <p className="muted small">
                        {reviewId ? `Saved as #${reviewId}` : "Unsaved preview"} &middot; {language}
                        {createdAt ? ` · ${new Date(createdAt).toLocaleString()}` : ""}
                    </p>
                </div>

                <div className="meta-pills">
                    <span className="pill">{summary.lines_of_code} lines</span>
                    <span className="pill">{summary.functions_analyzed} functions</span>
                </div>
            </div>

            <div className="summary-grid">
                <div className="stat-box">
                    <span className="stat-label">Total Issues</span>
                    <span className="stat-value">{summary.total_issues}</span>
                </div>

                <div className="stat-box stat-high">
                    <span className="stat-label">High</span>
                    <span className="stat-value">{summary.high}</span>
                </div>

                <div className="stat-box stat-medium">
                    <span className="stat-label">Medium</span>
                    <span className="stat-value">{summary.medium}</span>
                </div>

                <div className="stat-box stat-low">
                    <span className="stat-label">Low</span>
                    <span className="stat-value">{summary.low}</span>
                </div>
            </div>

            {displayedIssues.length === 0 ? (
                <div className="clean-banner">
                    No static analysis issues detected. Clean code!
                </div>
            ) : (
                <div className="issues-list">
                    {displayedIssues.map((issue, index) => (
                        <article
                            key={issue.id ?? `${issue.rule}-${issue.line}-${index}`}
                            className={`issue-card severity-${issue.severity}`}
                        >
                            <div className="issue-top">
                                <div className="issue-badges">
                                    <span className={`badge badge-${issue.severity}`}>
                                        {issue.severity}
                                    </span>

                                    <span className="badge badge-rule">
                                        {formatRuleName(issue.rule)}
                                    </span>
                                </div>

                                <span className="line-badge">
                                    Line {issue.line}
                                    {issue.column ? `:${issue.column}` : ""}
                                </span>
                            </div>

                            <p className="issue-message">
                                {issue.message}
                            </p>

                            <div className="suggestion-box">
                                <strong>Suggestion:</strong> {issue.suggestion}
                            </div>

                            {!issue.ai_explanation && issue.id && (
                                <button
                                    type="button"
                                    className="btn btn-primary"
                                    onClick={() => handleExplain(issue.id)}
                                    disabled={explainingIssueId === issue.id}
                                >
                                    {explainingIssueId === issue.id
                                        ? "Generating..."
                                        : "✨ Explain with AI"}
                                </button>
                            )}

                            {issue.ai_explanation && (
                                <div className="ai-box">
                                    <strong>AI Explanation:</strong>
                                    <p>{issue.ai_explanation}</p>
                                </div>
                            )}
                        </article>
                    ))}
                </div>
            )}
        </section>
    );
}