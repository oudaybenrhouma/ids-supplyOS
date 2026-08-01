/**
 * FileUpload — drag-and-drop + click file input.
 * Validates MIME type and size client-side before calling onFile.
 * Shows preview for images; shows filename + size for documents.
 * Never uploads directly — delegates to the caller or useFileUpload hook.
 *
 * Per docs/UI_UX.md §15: file upload patterns.
 * Max 25 MB, allowed types defined in constants.ts.
 */
"use client";

import { useCallback, useRef, useState } from "react";
import { Upload, FileText, X, ImageIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { formatFileSize } from "@/lib/utils";
import { ALLOWED_DOCUMENT_TYPES, MAX_FILE_SIZE_BYTES } from "@/lib/constants";

interface FileUploadProps {
  onFile: (file: File) => void;
  allowedTypes?: string[];
  maxSizeBytes?: number;
  accept?: string;
  multiple?: boolean;
  disabled?: boolean;
  label?: string;
  hint?: string;
  className?: string;
  /** Currently selected file for preview */
  currentFile?: File | null;
  onClear?: () => void;
  error?: string;
}

export function FileUpload({
  onFile,
  allowedTypes = ALLOWED_DOCUMENT_TYPES,
  maxSizeBytes = MAX_FILE_SIZE_BYTES,
  accept,
  multiple = false,
  disabled = false,
  label = "Glisser-déposer ou cliquer pour sélectionner",
  hint,
  className,
  currentFile,
  onClear,
  error,
}: FileUploadProps) {
  const [dragging, setDragging] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const validate = useCallback(
    (file: File): string | null => {
      if (!allowedTypes.includes(file.type)) {
        return `Type non autorisé: ${file.type}`;
      }
      if (file.size > maxSizeBytes) {
        return `Fichier trop volumineux (max ${formatFileSize(maxSizeBytes)})`;
      }
      if (file.size === 0) return "Le fichier est vide";
      return null;
    },
    [allowedTypes, maxSizeBytes],
  );

  const handleFile = useCallback(
    (file: File) => {
      const err = validate(file);
      if (err) {
        setLocalError(err);
        return;
      }
      setLocalError(null);
      onFile(file);
    },
    [validate, onFile],
  );

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      if (disabled) return;
      const file = e.dataTransfer.files[0];
      if (file) handleFile(file);
    },
    [disabled, handleFile],
  );

  const handleInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) handleFile(file);
      // Reset input so same file can be re-selected
      e.target.value = "";
    },
    [handleFile],
  );

  const displayError = error ?? localError;
  const isImage = currentFile?.type.startsWith("image/");

  if (currentFile) {
    return (
      <div
        className={cn(
          "flex items-center gap-3 rounded-lg border border-neutral-200 bg-neutral-50 px-4 py-3",
          className,
        )}
      >
        {isImage ? (
          <ImageIcon className="h-8 w-8 flex-shrink-0 text-brand-400" aria-hidden />
        ) : (
          <FileText className="h-8 w-8 flex-shrink-0 text-neutral-400" aria-hidden />
        )}
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium text-neutral-900">
            {currentFile.name}
          </p>
          <p className="text-xs text-neutral-500">
            {formatFileSize(currentFile.size)}
          </p>
        </div>
        {onClear && (
          <button
            type="button"
            onClick={onClear}
            className="flex-shrink-0 rounded p-1 text-neutral-400 hover:bg-neutral-200 hover:text-neutral-600"
            aria-label="Supprimer le fichier"
          >
            <X className="h-4 w-4" aria-hidden />
          </button>
        )}
      </div>
    );
  }

  return (
    <div className={cn("flex flex-col gap-1.5", className)}>
      <div
        className={cn(
          "flex flex-col items-center justify-center gap-2",
          "rounded-lg border-2 border-dashed p-8 text-center",
          "transition-colors duration-150",
          dragging
            ? "border-brand-400 bg-brand-50"
            : "border-neutral-200 bg-neutral-50 hover:border-brand-300",
          disabled && "cursor-not-allowed opacity-60",
          displayError && "border-error",
        )}
        onDragOver={(e) => { e.preventDefault(); if (!disabled) setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => !disabled && inputRef.current?.click()}
        role="button"
        tabIndex={disabled ? -1 : 0}
        aria-label={label}
        onKeyDown={(e) => e.key === "Enter" && !disabled && inputRef.current?.click()}
      >
        <Upload
          className={cn(
            "h-8 w-8",
            dragging ? "text-brand-500" : "text-neutral-400",
          )}
          aria-hidden
        />
        <div>
          <p className="text-sm font-medium text-neutral-700">{label}</p>
          {hint && (
            <p className="mt-0.5 text-xs text-neutral-400">{hint}</p>
          )}
          <p className="mt-0.5 text-xs text-neutral-400">
            Max {formatFileSize(maxSizeBytes)}
          </p>
        </div>

        <input
          ref={inputRef}
          type="file"
          className="sr-only"
          accept={accept ?? allowedTypes.join(",")}
          multiple={multiple}
          disabled={disabled}
          onChange={handleInputChange}
          aria-hidden
        />
      </div>

      {displayError && (
        <p className="text-xs text-error" role="alert">
          {displayError}
        </p>
      )}
    </div>
  );
}
