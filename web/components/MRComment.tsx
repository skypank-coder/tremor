"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useTremor } from "../lib/store";

export default function MRComment() {
  const review = useTremor((s) => s.review);
  const posted = useTremor((s) => s.posted);
  const postToMR = useTremor((s) => s.postToMR);

  if (!review) return <div className="muted">Run an analysis to generate the report.</div>;

  const isIssue = review.action === "issue";

  return (
    <div className="mr-comment">
      <div className="mr-comment-head">
        <span className={`route-pill ${isIssue ? "issue" : "comment"}`}>
          {isIssue ? "→ Files an ISSUE (human review)" : "→ Posts MR COMMENT"}
        </span>
        <span className="muted">
          confidence {(review.confidence * 100).toFixed(0)}% vs threshold{" "}
          {(review.threshold * 100).toFixed(0)}%
        </span>
      </div>

      <div className="gl-comment">
        <div className="gl-comment-bar">
          <span className="gl-avatar">🌐</span>
          <span className="gl-author">tremor-bot</span>
          <span className="muted">— automated review</span>
        </div>
        <div className="gl-body markdown">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{review.markdown}</ReactMarkdown>
        </div>
      </div>

      <button className={`btn ${posted ? "ghost" : ""}`} onClick={postToMR} disabled={posted}>
        {posted ? "✓ Posted" : isIssue ? "File issue" : "Post to MR"}
      </button>
    </div>
  );
}
