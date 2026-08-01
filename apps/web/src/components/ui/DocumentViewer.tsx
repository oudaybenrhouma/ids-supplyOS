/**
 * DocumentViewer — shell for viewing/downloading attached documents.
 * Shows file metadata and a download button that fetches the presigned URL.
 * For images: shows inline preview. For PDFs/other: shows download link.
 *
 * Never exposes raw storage keys/buckets to the user.
 */
"use client";

import { useState } from "react";
import {
  FileText,
  Download,
  ExternalLink,
  Image as ImageIcon,
  File,
  Eye,
  Loader2,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { formatFileSize, formatDate } from "@/lib/utils";
import { Button } from "./Button";
import { Badge } from "./Badge";

export interface DocumentMeta {
  id: string;
  title: string;
  document_type: string;
  mime_type?: string;
  original_filename?: string;
  file_name?: string;
  size_bytes?: number;
  expiry_date?: string;
  has_document?: boolean;
  status?: string;
  created_at?: string;
}

interface DocumentCardProps {
  doc: DocumentMeta;
  /** Async function that resolves to a presigned download URL */
  getDownloadUrl?: (docId: string) => Promise<string>;
  showExpiry?: boolean;
  className?: string;
}

function mimeToIcon(mime: string | undefined): React.ElementType {
  if (!mime) return File;
  if (mime.startsWith("image/")) return ImageIcon;
  if (mime === "application/pdf") return FileText;
  return File;
}

export function DocumentCard({
  doc,
  getDownloadUrl,
  showExpiry = false,
  className,
}: DocumentCardProps) {
  const [loading, setLoading] = useState(false);
  const Icon = mimeToIcon(doc.mime_type);
  const filename = doc.original_filename ?? doc.file_name ?? doc.title;

  const handleDownload = async () => {
    if (!getDownloadUrl) return;
    setLoading(true);
    try {
      const url = await getDownloadUrl(doc.id);
      window.open(url, "_blank", "noopener,noreferrer");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className={cn(
        "flex items-center gap-3 rounded-lg border border-neutral-200 bg-white px-4 py-3",
        "transition-colors hover:bg-neutral-50",
        className,
      )}
    >
      {/* Icon */}
      <div className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-md bg-neutral-100">
        <Icon className="h-5 w-5 text-neutral-500" aria-hidden />
      </div>

      {/* Info */}
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium text-neutral-900">
          {doc.title}
        </p>
        <div className="flex flex-wrap items-center gap-2 mt-0.5">
          {filename && filename !== doc.title && (
            <span className="text-xs text-neutral-500 truncate max-w-[200px]">
              {filename}
            </span>
          )}
          {doc.size_bytes !== undefined && (
            <span className="text-xs text-neutral-400">
              {formatFileSize(doc.size_bytes)}
            </span>
          )}
          {showExpiry && doc.expiry_date && (
            <span className="text-xs text-neutral-500">
              Expire: {formatDate(doc.expiry_date)}
            </span>
          )}
          {doc.status && (
            <Badge variant="default" className="text-[10px]">
              {doc.status}
            </Badge>
          )}
        </div>
      </div>

      {/* Actions */}
      {getDownloadUrl && (
        <Button
          variant="outline"
          size="icon-sm"
          onClick={handleDownload}
          loading={loading}
          aria-label={`Télécharger ${filename}`}
        >
          {loading ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden />
          ) : (
            <Download className="h-3.5 w-3.5" aria-hidden />
          )}
        </Button>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ //
// DocumentList — renders a list of DocumentCards
// ------------------------------------------------------------------ //

interface DocumentListProps {
  documents: DocumentMeta[];
  getDownloadUrl?: (docId: string) => Promise<string>;
  emptyMessage?: string;
  showExpiry?: boolean;
  className?: string;
}

export function DocumentList({
  documents,
  getDownloadUrl,
  emptyMessage = "Aucun document joint",
  showExpiry,
  className,
}: DocumentListProps) {
  if (documents.length === 0) {
    return (
      <p className="py-4 text-center text-sm text-neutral-400">{emptyMessage}</p>
    );
  }

  return (
    <div className={cn("flex flex-col gap-2", className)}>
      {documents.map((doc) => (
        <DocumentCard
          key={doc.id}
          doc={doc}
          getDownloadUrl={getDownloadUrl}
          showExpiry={showExpiry}
        />
      ))}
    </div>
  );
}
