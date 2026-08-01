/**
 * useFileUpload — validates and submits a file via the documents API.
 * Enforces allowed MIME types and 25 MB size limit client-side
 * (backend enforces independently).
 */
"use client";

import { useCallback, useState } from "react";
import { apiClient } from "@/lib/api/client";
import { useToast } from "./useToast";
import { ALLOWED_DOCUMENT_TYPES, MAX_FILE_SIZE_BYTES } from "@/lib/constants";

export interface UploadOptions {
  documentType: string;
  title: string;
  organizationId?: string;
  productId?: string;
  rfqId?: string;
  language?: string;
  allowedTypes?: string[];
  maxSizeBytes?: number;
}

export interface UploadResult {
  documentId: string;
  fileId: string;
  fileName: string;
  mimeType: string;
  sizeBytes: number;
}

export function useFileUpload() {
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const { error, success } = useToast();

  const validate = useCallback(
    (
      file: File,
      allowedTypes = ALLOWED_DOCUMENT_TYPES,
      maxSize = MAX_FILE_SIZE_BYTES
    ): string | null => {
      if (!allowedTypes.includes(file.type)) {
        return `Type de fichier non autorisé: ${file.type}`;
      }
      if (file.size > maxSize) {
        const mb = maxSize / (1024 * 1024);
        return `Le fichier dépasse la limite de ${mb} MB`;
      }
      if (file.size === 0) {
        return "Le fichier est vide";
      }
      return null;
    },
    []
  );

  const upload = useCallback(
    async (
      file: File,
      options: UploadOptions
    ): Promise<UploadResult | null> => {
      const validationError = validate(
        file,
        options.allowedTypes,
        options.maxSizeBytes
      );
      if (validationError) {
        error("Fichier invalide", validationError);
        return null;
      }

      setUploading(true);
      setProgress(0);

      try {
        const formData = new FormData();
        formData.append("file", file);
        formData.append("document_type", options.documentType);
        formData.append("title", options.title);
        if (options.organizationId) {
          formData.append("organization_id", options.organizationId);
        }
        if (options.productId) {
          formData.append("product_id", options.productId);
        }
        if (options.rfqId) {
          formData.append("rfq_id", options.rfqId);
        }
        formData.append("language", options.language ?? "fr");

        const response = await apiClient.post<{
          document: {
            id: string;
            file_id: string;
            original_filename: string;
            mime_type: string;
            size_bytes: number;
          };
        }>("/documents/upload", formData, {
          headers: { "Content-Type": "multipart/form-data" },
          onUploadProgress: (e) => {
            if (e.total) {
              setProgress(Math.round((e.loaded / e.total) * 100));
            }
          },
        });

        const doc = response.data.document;
        success("Fichier uploadé", file.name);
        return {
          documentId: doc.id,
          fileId: doc.file_id,
          fileName: doc.original_filename,
          mimeType: doc.mime_type,
          sizeBytes: doc.size_bytes,
        };
      } catch (err) {
        error("Upload échoué", "Veuillez réessayer ou vérifier votre connexion.");
        console.error("[useFileUpload]", err);
        return null;
      } finally {
        setUploading(false);
        setProgress(0);
      }
    },
    [validate, error, success]
  );

  return { upload, uploading, progress, validate };
}
