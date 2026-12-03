import { AlertTriangle, FileCheck2, FlaskConical } from 'lucide-react';

export const NOTICE_A_TEXT =
  'Research prototype on simulated C-MAPSS data. Not for maintenance or safety decisions.';
export const NOTICE_B_TEXT =
  'Relevance labels were assigned by an LLM (single annotator) and are not human-reviewed.';
export const NOTICE_C_TEXT =
  'The validator checks that cited sources exist and were retrieved and that numbers match. It does not verify that the reasoning is correct.';

/**
 * Mandatory persistent notices (Section 1 rule 4, non-dismissible).
 * Notice A is rendered on every page; Notice B on Axis 3/relevance pages + Footer;
 * Notice C on every page displaying explanations + available compactly in Footer.
 */
export function NoticeBar({
  showNoticeB = false,
  showNoticeC = false,
}: {
  showNoticeB?: boolean;
  showNoticeC?: boolean;
}) {
  return (
    <aside aria-label="Mandatory study notices" className="space-y-1.5">
      <div
        role="note"
        data-notice="A"
        className="flex items-start gap-2 rounded-md border border-[var(--notice-border)] bg-[var(--notice-bg)] px-3 py-2 text-xs text-[var(--notice-text)]"
      >
        <FlaskConical className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <p>
          <strong>Simulated prototype (Notice A):</strong> {NOTICE_A_TEXT}
        </p>
      </div>
      {showNoticeB ? (
        <div
          role="note"
          data-notice="B"
          className="flex items-start gap-2 rounded-md border border-[var(--warn-border)] bg-[var(--warn-bg)] px-3 py-2 text-xs text-[var(--warn-text)]"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <p>
            <strong>Annotation notice (Notice B):</strong> {NOTICE_B_TEXT}
          </p>
        </div>
      ) : null}
      {showNoticeC ? (
        <div
          role="note"
          data-notice="C"
          className="flex items-start gap-2 rounded-md border border-[var(--info-border)] bg-[var(--info-bg)] px-3 py-2 text-xs text-[var(--info-text)]"
        >
          <FileCheck2 className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <p>
            <strong>Validator scope (Notice C):</strong> {NOTICE_C_TEXT}
          </p>
        </div>
      ) : null}
    </aside>
  );
}
