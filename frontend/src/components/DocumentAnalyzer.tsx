import { useRef, useState } from "react";
import styles from "./DocumentAnalyzer.module.css";

// ---------------------------------------------------------------------------
// Types — mirror the JSON shape returned by POST /analyze-document
// ---------------------------------------------------------------------------

interface ComplianceResult {
  compliant: boolean;
  violations: string[];
}

interface GuardrailResult {
  safe: boolean;
  reason: string;
}

interface PIIFinding {
  type: string;
  count: number;
  examples: string[];
}

interface PIIResult {
  pii_found: boolean;
  total_count: number;
  findings: PIIFinding[];
}

interface AnalysisResponse {
  filename: string;
  compliance_result: ComplianceResult;
  guardrail_result: GuardrailResult;
  pii_result: PIIResult;
}

type Status = "idle" | "loading" | "success" | "error";

const PII_LABELS: Record<string, string> = {
  emails: "Email addresses",
  phone_numbers: "Phone numbers",
  credit_cards: "Credit card numbers",
  ssn: "Social Security Numbers",
};

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export default function DocumentAnalyzer() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string>("");
  const inputRef = useRef<HTMLInputElement>(null);

  // Track the selected file and reset any previous results.
  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const selected = e.target.files?.[0] ?? null;
    setFile(selected);
    setResult(null);
    setStatus("idle");
    setErrorMessage("");
  }

  // POST the file to the backend and store the response in component state.
  async function handleAnalyze() {
    if (!file) return;

    setStatus("loading");
    setResult(null);
    setErrorMessage("");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch("http://localhost:8000/analyze-document", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const err = await response.json().catch(() => ({ detail: "Unknown error" }));
        throw new Error(err.detail ?? `HTTP ${response.status}`);
      }

      const data: AnalysisResponse = await response.json();
      setResult(data);
      setStatus("success");
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Unexpected error.");
      setStatus("error");
    }
  }

  function handleReset() {
    setFile(null);
    setResult(null);
    setStatus("idle");
    setErrorMessage("");
    if (inputRef.current) inputRef.current.value = "";
  }

  const isLoading = status === "loading";

  return (
    <div className={styles.wrapper}>
      <header className={styles.header}>
        <h1 className={styles.title}>Document Compliance Agent</h1>
        <p className={styles.subtitle}>
          Upload a document to scan for PII, prompt injection, and compliance violations.
        </p>
      </header>

      {/* Upload section */}
      <section className={styles.card}>
        <label className={styles.fileLabel} htmlFor="file-input">
          {file ? file.name : "Choose a file — PDF, DOCX, PNG, JPG"}
        </label>
        <input
          id="file-input"
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,.png,.jpg,.jpeg"
          className={styles.fileInput}
          onChange={handleFileChange}
        />

        <div className={styles.actions}>
          <button
            className={styles.analyzeBtn}
            onClick={handleAnalyze}
            disabled={!file || isLoading}
          >
            {isLoading ? "Analyzing…" : "Analyze Document"}
          </button>

          {(file || result) && (
            <button className={styles.resetBtn} onClick={handleReset}>
              Reset
            </button>
          )}
        </div>
      </section>

      {/* Error state */}
      {status === "error" && (
        <div className={`${styles.card} ${styles.errorCard}`}>
          <p className={styles.errorText}>Error: {errorMessage}</p>
        </div>
      )}

      {/* Results section — only rendered once a successful response arrives */}
      {status === "success" && result && (
        <section className={styles.results}>
          <h2 className={styles.resultsTitle}>Analysis Results</h2>
          <p className={styles.filename}>File: {result.filename}</p>

          {/* Guardrail result */}
          <div className={`${styles.card} ${result.guardrail_result.safe ? styles.safeCard : styles.dangerCard}`}>
            <h3 className={styles.cardHeading}>Prompt Injection Guard</h3>
            <p className={styles.statusBadge}>
              {result.guardrail_result.safe ? "✓ Safe" : "✗ Injection Detected"}
            </p>
            <p className={styles.cardDetail}>{result.guardrail_result.reason}</p>
          </div>

          {/* PII detection result */}
          <div className={`${styles.card} ${result.pii_result.pii_found ? styles.warnCard : styles.safeCard}`}>
            <h3 className={styles.cardHeading}>PII Detection & Redaction</h3>
            <p className={styles.statusBadge}>
              {result.pii_result.pii_found
                ? `⚠ ${result.pii_result.total_count} PII item${result.pii_result.total_count > 1 ? "s" : ""} found & redacted`
                : "✓ No PII detected"}
            </p>

            {result.pii_result.findings.length > 0 && (
              <ul className={styles.violationsList}>
                {result.pii_result.findings.map((f, i) => (
                  <li key={i} className={styles.violationItem}>
                    <strong>{PII_LABELS[f.type] ?? f.type}</strong>: {f.count} found
                    <span className={styles.piiExamples}>
                      {" "}({f.examples.join(", ")})
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Compliance result */}
          <div className={`${styles.card} ${result.compliance_result.compliant ? styles.safeCard : styles.warnCard}`}>
            <h3 className={styles.cardHeading}>Compliance Check</h3>
            <p className={styles.statusBadge}>
              {result.compliance_result.compliant ? "✓ Compliant" : "✗ Non-Compliant"}
            </p>

            {result.compliance_result.violations.length > 0 ? (
              <>
                <p className={styles.violationsLabel}>Violations:</p>
                <ul className={styles.violationsList}>
                  {result.compliance_result.violations.map((v, i) => (
                    <li key={i} className={styles.violationItem}>{v}</li>
                  ))}
                </ul>
              </>
            ) : (
              <p className={styles.cardDetail}>No violations found.</p>
            )}
          </div>
        </section>
      )}
    </div>
  );
}
