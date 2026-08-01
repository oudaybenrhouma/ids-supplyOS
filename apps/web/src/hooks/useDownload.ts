/**
 * useDownload — trigger a file download from a presigned URL or blob.
 *
 * Usage:
 *   const { download, downloading } = useDownload();
 *   await download(presignedUrl, "datasheet.pdf");
 */
"use client";

import { useCallback, useState } from "react";
import { useToast } from "./useToast";

export function useDownload() {
  const [downloading, setDownloading] = useState(false);
  const { error } = useToast();

  const download = useCallback(
    async (url: string, filename?: string): Promise<void> => {
      setDownloading(true);
      try {
        const response = await fetch(url, { credentials: "include" });
        if (!response.ok) {
          throw new Error(`Download failed: ${response.statusText}`);
        }
        const blob = await response.blob();
        const objectUrl = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = objectUrl;
        anchor.download = filename ?? "download";
        document.body.appendChild(anchor);
        anchor.click();
        document.body.removeChild(anchor);
        URL.revokeObjectURL(objectUrl);
      } catch (err) {
        error(
          "Téléchargement échoué",
          "Impossible de télécharger le fichier. Veuillez réessayer."
        );
        console.error("[useDownload]", err);
      } finally {
        setDownloading(false);
      }
    },
    [error]
  );

  return { download, downloading };
}
