const API_BASE_URL =
    import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function parseErrorMessage(response) {
    try {
        const data = await response.json();

        if (typeof data.detail === "string") {
            return data.detail;
        }

        if (Array.isArray(data.detail) && data.detail.length > 0) {
            return data.detail[0].msg || "Validation failed.";
        }
    } catch {
        // Fall through to status text when response body is not JSON.
    }

    return `Request failed with status ${response.status}.`;
}

async function request(path, options = {}) {
    const response = await fetch(`${API_BASE_URL}${path}`, {
        headers: {
            "Content-Type": "application/json",
            ...options.headers,
        },
        ...options,
    });

    if (!response.ok) {
        throw new Error(await parseErrorMessage(response));
    }

    if (response.status === 204) {
        return null;
    }

    return response.json();
}

export function checkHealth() {
    return request("/health");
}

export function submitReview(payload) {
    return request("/api/v1/review", {
        method: "POST",
        body: JSON.stringify(payload),
    });
}

export function fetchReviews(limit = 20) {
    return request(`/api/v1/reviews?limit=${limit}`);
}

export function fetchReviewDetail(reviewId) {
    return request(`/api/v1/reviews/${reviewId}`);
}

export function deleteReview(reviewId) {
    return request(`/api/v1/reviews/${reviewId}`, {
        method: "DELETE",
    });
}

export function clearReviews() {
    return request("/api/v1/reviews", {
        method: "DELETE",
    });
}

export function explainIssue(issueId) {
    return request(`/api/v1/issues/${issueId}/explain`, {
        method: "POST",
    });
}

export function fetchGitHubRepo(owner, repo) {
    return request(
        `/api/v1/github/repos/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}`
    );
}

export function fetchGitHubPulls(owner, repo, state = "open") {
    return request(
        `/api/v1/github/repos/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/pulls?state=${state}`
    );
}

export function analyzeGitHubPR(payload) {
    return request("/api/v1/github/analyze-pr", {
        method: "POST",
        body: JSON.stringify(payload),
    });
}