const SAMPLE_CODE = `import os
import json

def check_data(items):
    data = json.loads(items)
    total = 0
    for item in data:
        if item > 0 and item < 100:
            if item % 2 == 0 or item % 3 == 0:
                total += item
    return total
`;

export default function CodeInputPanel({
    code,
    setCode,
    filename,
    setFilename,
    maxFunctionLines,
    setMaxFunctionLines,
    maxComplexity,
    setMaxComplexity,
    onSubmit,
    isSubmitting,
    error,
}) {
    const lineCount = code ? code.split("\n").length : 0;

    function handleFileUpload(event) {
        const file = event.target.files?.[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = (e) => {
            const content = typeof e.target?.result === "string" ? e.target.result : "";
            setCode(content);
            setFilename(file.name);
        };
        reader.readAsText(file);

        // Reset input so re-uploading the same edited file still triggers onChange.
        event.target.value = "";
    }

    function handleLoadSample() {
        setCode(SAMPLE_CODE);
        setFilename("sample_analysis.py");
    }

    function handleFormSubmit(event) {
        event.preventDefault();
        if (!code.trim() || isSubmitting) return;
        onSubmit();
    }

    return (
        <section className="card">
            <div className="card-header">
                <div>
                    <h2>Submit Python Code</h2>
                    <p className="muted">Paste code below or upload a <code>.py</code> file to analyze.</p>
                </div>
                <div className="header-actions">
                    <button type="button" className="btn btn-secondary" onClick={handleLoadSample}>
                        Load Sample
                    </button>
                    <label className="btn btn-secondary file-label">
                        Upload .py
                        <input
                            type="file"
                            accept=".py,text/x-python"
                            onChange={handleFileUpload}
                            hidden
                        />
                    </label>
                </div>
            </div>

            <form onSubmit={handleFormSubmit} className="editor-form">
                <div className="controls-row">
                    <div className="field field-grow">
                        <label htmlFor="filename">Filename</label>
                        <input
                            id="filename"
                            type="text"
                            value={filename}
                            onChange={(e) => setFilename(e.target.value)}
                            placeholder="snippet.py"
                            maxLength={255}
                        />
                    </div>

                    <div className="field">
                        <label htmlFor="max-lines">Max func lines</label>
                        <input
                            id="max-lines"
                            type="number"
                            min={5}
                            max={200}
                            value={maxFunctionLines}
                            onChange={(e) => setMaxFunctionLines(Number(e.target.value) || 30)}
                        />
                    </div>

                    <div className="field">
                        <label htmlFor="max-complexity">Max complexity</label>
                        <input
                            id="max-complexity"
                            type="number"
                            min={2}
                            max={50}
                            value={maxComplexity}
                            onChange={(e) => setMaxComplexity(Number(e.target.value) || 10)}
                        />
                    </div>
                </div>

                <div className="field">
                    <div className="textarea-label-row">
                        <label htmlFor="source-code">Source Code</label>
                        <span className="muted small">{lineCount} lines</span>
                    </div>
                    <textarea
                        id="source-code"
                        className="code-editor"
                        value={code}
                        onChange={(e) => setCode(e.target.value)}
                        placeholder="Paste your Python source code here..."
                        spellCheck={false}
                        rows={12}
                    />
                </div>

                {error && <div className="error-banner">{error}</div>}

                <div className="form-footer">
                    <button
                        type="button"
                        className="btn btn-ghost"
                        onClick={() => setCode("")}
                        disabled={!code || isSubmitting}
                    >
                        Clear
                    </button>
                    <button
                        type="submit"
                        className="btn btn-primary"
                        disabled={!code.trim() || isSubmitting}
                    >
                        {isSubmitting ? "Analyzing..." : "Analyze Code"}
                    </button>
                </div>
            </form>
        </section>
    );
}