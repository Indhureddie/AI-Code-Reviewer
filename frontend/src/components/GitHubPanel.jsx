import { useState } from "react";
import {
    analyzeGitHubPR,
    fetchGitHubPulls,
    fetchGitHubRepo,
} from "../api/client";

export default function GitHubPanel({ onAnalyzed, onOpenSavedReview }) {
    const [owner, setOwner] = useState("");
    const [repo, setRepo] = useState("");
    const [repoInfo, setRepoInfo] = useState(null);
    const [pulls, setPulls] = useState([]);
    const [postComment, setPostComment] = useState(false);

    const [isConnecting, setIsConnecting] = useState(false);
    const [analyzingPr, setAnalyzingPr] = useState(null);
    const [result, setResult] = useState(null);
    const [error, setError] = useState("");

    async function handleConnect(event) {
        event.preventDefault();
        const cleanOwner = owner.trim();
        const cleanRepo = repo.trim();
        if (!cleanOwner || !cleanRepo) return;

        setError("");
        setResult(null);
        setIsConnecting(true);
        try {
            const info = await fetchGitHubRepo(cleanOwner, cleanRepo);
            const prList = await fetchGitHubPulls(cleanOwner, cleanRepo, "open");
            setRepoInfo(info);
            setPulls(prList);
        } catch (err) {
            setRepoInfo(null);
            setPulls([]);
            setError(err.message);
        } finally {
            setIsConnecting(false);
        }
    }

    async function handleAnalyzePR(pullNumber) {
        setError("");
        setAnalyzingPr(pullNumber);
        setResult(null);
        try {
            const data = await analyzeGitHubPR({
                owner: owner.trim(),
                repo: repo.trim(),
                pull_number: pullNumber,
                post_comment: postComment,
            });
            setResult(data);
            if (onAnalyzed) {
                await onAnalyzed();
            }
        } catch (err) {
            setError(err.message);
        } finally {
            setAnalyzingPr(null);
        }
    }

    return (
        <div className="main-column">
            <section className="card">
                <div className="card-header">
                    <div>
                        <h2>Connect GitHub Repository</h2>
                        <p className="muted small">
                            Inspect open Pull Requests and run AST review on every changed{" "}
                            <code>.py</code> file.
                        </p>
                    </div>
                </div>

                <form onSubmit={handleConnect} className="controls-row">
                    <div className="field field-grow">
                        <label htmlFor="gh-owner">Owner / Organization</label>
                        <input
                            id="gh-owner"
                            type="text"
                            value={owner}
                            onChange={(e) => setOwner(e.target.value)}
                            placeholder="e.g. your-github-username"
                        />
                    </div>
                    <div className="field field-grow">
                        <label htmlFor="gh-repo">Repository Name</label>
                        <input
                            id="gh-repo"
                            type="text"
                            value={repo}
                            onChange={(e) => setRepo(e.target.value)}
                            placeholder="e.g. AI-Code-Reviewer"
                        />
                    </div>
                    <div className="field align-end">
                        <button
                            type="submit"
                            className="btn btn-primary"
                            disabled={!owner.trim() || !repo.trim() || isConnecting}
                        >
                            {isConnecting ? "Connecting..." : "Connect Repo"}
                        </button>
                    </div>
                </form>

                {error && <div className="error-banner mt-12">{error}</div>}

                {repoInfo && (
                    <div className="repo-banner mt-12">
                        <div>
                            <strong>{repoInfo.full_name}</strong>{" "}
                            <span className="pill">{repoInfo.private ? "Private" : "Public"}</span>{" "}
                            {repoInfo.language && <span className="pill">{repoInfo.language}</span>}
                            {repoInfo.description && (
                                <p className="muted small mt-4">{repoInfo.description}</p>
                            )}
                        </div>
                        <a
                            href={repoInfo.html_url}
                            target="_blank"
                            rel="noreferrer"
                            className="btn btn-secondary btn-sm"
                        >
                            Open on GitHub
                        </a>
                    </div>
                )}
            </section>

            {repoInfo && (
                <section className="card">
                    <div className="card-header">
                        <div>
                            <h2>Open Pull Requests ({pulls.length})</h2>
                            <p className="muted small">
                                Every analyzed file is saved to your PostgreSQL Review History.
                            </p>
                        </div>
                        <label className="checkbox-label">
                            <input
                                type="checkbox"
                                checked={postComment}
                                onChange={(e) => setPostComment(e.target.checked)}
                            />
                            Post review comment to GitHub PR
                        </label>
                    </div>

                    {pulls.length === 0 ? (
                        <p className="muted small">
                            No open pull requests found in this repository. Open a test PR with a{" "}
                            <code>.py</code> file to try automated review!
                        </p>
                    ) : (
                        <ul className="pr-list">
                            {pulls.map((pr) => (
                                <li key={pr.number} className="pr-item">
                                    <div>
                                        <div className="pr-title">
                                            <span className="line-badge">#{pr.number}</span>{" "}
                                            <strong>{pr.title}</strong>
                                        </div>
                                        <p className="muted small mt-4">
                                            by {pr.author} &middot; <code>{pr.head_ref}</code> &rarr;{" "}
                                            <code>{pr.base_ref}</code>
                                        </p>
                                    </div>
                                    <button
                                        type="button"
                                        className="btn btn-ai btn-sm"
                                        disabled={analyzingPr !== null}
                                        onClick={() => handleAnalyzePR(pr.number)}
                                    >
                                        {analyzingPr === pr.number ? "Analyzing..." : "Analyze PR"}
                                    </button>
                                </li>
                            ))}
                        </ul>
                    )}
                </section>
            )}

            {result && (
                <section className="card">
                    <div className="card-header">
                        <div>
                            <h2>
                                PR #{result.pull_number} Analysis: {result.pr_title}
                            </h2>
                            <p className="muted small">
                                {result.files_analyzed} Python file(s) analyzed &middot;{" "}
                                {result.total_issues} total issue(s)
                            </p>
                        </div>
                        {result.comment_posted && result.comment_url && (
                            <a
                                href={result.comment_url}
                                target="_blank"
                                rel="noreferrer"
                                className="btn btn-primary btn-sm"
                            >
                                View Posted Comment
                            </a>
                        )}
                    </div>

                    {result.file_reviews.length === 0 ? (
                        <p className="muted small">
                            No added or modified <code>.py</code> files were found in this PR.
                        </p>
                    ) : (
                        <div className="issues-list">
                            {result.file_reviews.map((fr) => (
                                <article key={fr.review_id} className="issue-card severity-low">
                                    <div className="issue-top">
                                        <div className="issue-badges">
                                            <span className="mono">{fr.filename}</span>
                                            <span className="badge badge-rule">{fr.status}</span>
                                            <span
                                                className={`badge ${fr.summary.high > 0
                                                    ? "badge-high"
                                                    : fr.summary.medium > 0
                                                        ? "badge-medium"
                                                        : fr.summary.total_issues > 0
                                                            ? "badge-low"
                                                            : "badge-clean"
                                                    }`}
                                            >
                                                {fr.summary.total_issues} issues
                                            </span>
                                        </div>
                                        <button
                                            type="button"
                                            className="btn btn-secondary btn-sm"
                                            onClick={() => onOpenSavedReview(fr.review_id)}
                                        >
                                            Open Report &amp; AI Explain
                                        </button>
                                    </div>
                                </article>
                            ))}
                        </div>
                    )}
                </section>
            )}
        </div>
    );
}