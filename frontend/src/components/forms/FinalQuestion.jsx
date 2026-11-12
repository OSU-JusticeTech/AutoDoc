import { useState } from "react";
import api from "../../api";

function downloadFilename(contentDisposition) {
  const match = contentDisposition?.match(/filename\*=UTF-8''([^;]+)/i);
  if (!match) throw new Error("Download filename is missing.");
  return decodeURIComponent(match[1]);
}

export default function FinalQuestion({ formId, projectId, interviewToken, question, disabled = false }) {
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState("");

  async function handleDownload() {
    setDownloading(true);
    setDownloadError("");

    try {
      const response = await api.post(
        `/api/projects/${projectId}/forms/${formId}/interview/download`,
        { interview_token: interviewToken },
        { responseType: "blob" },
      );
      
      const filename = downloadFilename(response.headers["content-disposition"]);
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      
      document.body.appendChild(link);
      
      link.click();
      link.remove();
      
      setTimeout(() => URL.revokeObjectURL(url), 0);
    } catch {
      setDownloadError("We could not download the document. Please try again.");
    } finally {
      setDownloading(false);
    }
  }

  return (
    <div className="autodoc-form-panel autodoc-final-card" role="group" aria-roledescription="Card" aria-label="Form complete">
      <div className="autodoc-panel-content">
        <h2 className="bux-h1">Form complete</h2>
        <div>Your form response was accepted and has been generated.</div>
        {question.downloadUrl && (
          <button className="bux-button bux-button--primary" disabled={downloading || disabled} onClick={handleDownload} type="button">
            {downloading ? "Downloading..." : "Download document"}
          </button>
        )}
        {downloadError && <p role="alert">{downloadError}</p>}
      </div>
    </div>
  );
}
