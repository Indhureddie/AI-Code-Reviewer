export default function HistorySidebar({
    reviews,
    selectedId,
    onSelect,
    onDelete,
    onClear,
    onRefresh,
    isLoading,
}) {
    return (
        <aside className="card sidebar-card">
            <div className="sidebar-header">
                <div>
                    <h2>Review History</h2>
                    <p className="muted small">{reviews.length} saved</p>
                </div>

                <div className="sidebar-actions">
                    <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        onClick={onRefresh}
                        disabled={isLoading}
                    >
                        {isLoading ? "..." : "Refresh"}
                    </button>

                    <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        onClick={onClear}
                        disabled={reviews.length === 0}
                    >
                        Clear
                    </button>
                </div>
            </div>

            {reviews.length === 0 ? (
                <p className="muted small empty-history">
                    No reviews saved yet. Run your first analysis to populate history.
                </p>
            ) : (
                <ul className="history-list">
                    {reviews.map((item) => {
                        const isActive = item.review_id === selectedId;

                        const countClass =
                            item.summary.high > 0
                                ? "badge-high"
                                : item.summary.medium > 0
                                    ? "badge-medium"
                                    : item.summary.total_issues > 0
                                        ? "badge-low"
                                        : "badge-clean";

                        return (
                            <li
                                key={item.review_id}
                                className={`history-item ${isActive ? "active" : ""}`}
                                onClick={() => onSelect(item.review_id)}
                            >
                                <div className="history-item-top">
                                    <span
                                        className="history-filename mono"
                                        title={item.filename}
                                    >
                                        {item.filename}
                                    </span>

                                    <button
                                        type="button"
                                        className="delete-btn"
                                        title="Delete review"
                                        onClick={(event) => {
                                            event.stopPropagation();
                                            onDelete(item.review_id);
                                        }}
                                    >
                                        &times;
                                    </button>
                                </div>

                                <div className="history-item-meta">
                                    <span className={`badge ${countClass}`}>
                                        {item.summary.total_issues}{" "}
                                        {item.summary.total_issues === 1
                                            ? "issue"
                                            : "issues"}
                                    </span>

                                    <span className="muted small">
                                        #{item.review_id}
                                    </span>
                                </div>

                                <p className="muted tiny">
                                    {new Date(item.created_at).toLocaleString()}
                                </p>
                            </li>
                        );
                    })}
                </ul>
            )}
        </aside>
    );
}