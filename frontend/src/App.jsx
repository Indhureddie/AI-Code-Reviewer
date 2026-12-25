import { useEffect, useState } from "react";
import {
  checkHealth,
  deleteReview,
  clearReviews,
  explainIssue,
  fetchReviewDetail,
  fetchReviews,
  submitReview,
} from "./api/client";
import CodeInputPanel from "./components/CodeInputPanel";
import GitHubPanel from "./components/GitHubPanel";
import HistorySidebar from "./components/HistorySidebar";
import ReviewResults from "./components/ReviewResults";
import "./App.css";

export default function App() {
  const [activeTab, setActiveTab] = useState("editor");
  const [apiStatus, setApiStatus] = useState("checking");
  const [code, setCode] = useState("");
  const [filename, setFilename] = useState("snippet.py");
  const [maxFunctionLines, setMaxFunctionLines] = useState(30);
  const [maxComplexity, setMaxComplexity] = useState(10);

  const [currentReview, setCurrentReview] = useState(null);
  const [history, setHistory] = useState([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [explainingIssueId, setExplainingIssueId] = useState(null);
  const [explainErrors, setExplainErrors] = useState({});
  const [error, setError] = useState("");

  async function loadHistory() {
    setIsLoadingHistory(true);

    try {
      const items = await fetchReviews(20);
      setHistory(items);
    } catch (err) {
      setError(`Could not load review history: ${err.message}`);
    } finally {
      setIsLoadingHistory(false);
    }
  }

  useEffect(() => {
    async function bootstrap() {
      try {
        await checkHealth();
        setApiStatus("online");
        await loadHistory();
      } catch {
        setApiStatus("offline");
      }
    }

    bootstrap();
  }, []);

  async function handleSubmitReview() {
    setError("");
    setExplainErrors({});
    setIsSubmitting(true);

    try {
      const result = await submitReview({
        code,
        filename: filename.trim() || "snippet.py",
        max_function_lines: maxFunctionLines,
        max_complexity: maxComplexity,
      });

      setCurrentReview(result);
      setApiStatus("online");
      await loadHistory();
    } catch (err) {
      setError(err.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSelectHistory(reviewId) {
    setError("");
    setExplainErrors({});

    try {
      const detail = await fetchReviewDetail(reviewId);

      setCurrentReview(detail);
      setCode(detail.source_code);
      setFilename(detail.filename);
      setActiveTab("editor");
    } catch (err) {
      setError(`Could not load review #${reviewId}: ${err.message}`);
    }
  }

  async function handleDeleteHistory(reviewId) {
    setError("");

    try {
      await deleteReview(reviewId);

      setHistory((prev) =>
        prev.filter((item) => item.review_id !== reviewId)
      );

      if (currentReview?.review_id === reviewId) {
        setCurrentReview(null);
      }
    } catch (err) {
      setError(`Could not delete review #${reviewId}: ${err.message}`);
    }
  }

  async function handleClearHistory() {
    setError("");

    try {
      await clearReviews();

      setHistory([]);
      setCurrentReview(null);
    } catch (err) {
      setError(`Could not clear history: ${err.message}`);
    }
  }

  async function handleExplainIssue(issueId, force = false) {
    setExplainingIssueId(issueId);
    setExplainErrors((prev) => ({ ...prev, [issueId]: null }));

    try {
      const data = await explainIssue(issueId, force);

      setCurrentReview((prev) => {
        if (!prev) return prev;

        return {
          ...prev,
          issues: prev.issues.map((item) =>
            item.id === issueId
              ? { ...item, ai_explanation: data.ai_explanation }
              : item
          ),
        };
      });
    } catch (err) {
      setExplainErrors((prev) => ({
        ...prev,
        [issueId]: err.message,
      }));
    } finally {
      setExplainingIssueId(null);
    }
  }

  return (
    <div className="app-shell">
      <header className="top-bar">
        <div className="brand">
          <span className="brand-icon" aria-hidden="true">
            &lt;/&gt;
          </span>

          <div>
            <h1>AI-Assisted Code Review Platform</h1>
            <p className="muted small">
              Static Python AST · Gemini AI Explanations · GitHub PR Review
            </p>
          </div>
        </div>

        <span className={`status-pill status-${apiStatus}`}>
          <span className="status-dot" />

          {apiStatus === "online"
            ? "API Online"
            : apiStatus === "offline"
              ? "API Offline"
              : "Connecting..."}
        </span>
      </header>

      <main className="layout-grid">
        <HistorySidebar
          reviews={history}
          selectedId={currentReview?.review_id ?? null}
          onSelect={handleSelectHistory}
          onDelete={handleDeleteHistory}
          onClear={handleClearHistory}
          onRefresh={loadHistory}
          isLoading={isLoadingHistory}
        />

        <div className="main-column">
          <div className="tab-bar">
            <button
              type="button"
              className={`tab-btn ${activeTab === "editor" ? "active" : ""}`}
              onClick={() => setActiveTab("editor")}
            >
              Code Editor
            </button>

            <button
              type="button"
              className={`tab-btn ${activeTab === "github" ? "active" : ""}`}
              onClick={() => setActiveTab("github")}
            >
              GitHub PR Review
            </button>
          </div>

          {activeTab === "editor" ? (
            <>
              <CodeInputPanel
                code={code}
                setCode={setCode}
                filename={filename}
                setFilename={setFilename}
                maxFunctionLines={maxFunctionLines}
                setMaxFunctionLines={setMaxFunctionLines}
                maxComplexity={maxComplexity}
                setMaxComplexity={setMaxComplexity}
                onSubmit={handleSubmitReview}
                isSubmitting={isSubmitting}
                error={error}
              />

              <ReviewResults
                review={currentReview}
                onExplainIssue={handleExplainIssue}
                explainingIssueId={explainingIssueId}
                explainErrors={explainErrors}
              />
            </>
          ) : (
            <GitHubPanel
              onAnalyzed={loadHistory}
              onOpenSavedReview={handleSelectHistory}
            />
          )}
        </div>
      </main>
    </div>
  );
}