import { getToken } from "@/lib/auth";

export function openFile(url: string): void {
  const path = new URL(url).pathname;
  const token = getToken();
  if (!token) {
    window.open("/api/staff" + path, "_blank", "noopener");
    return;
  }
  const form = document.createElement("form");
  form.method = "post";
  form.target = "_blank";
  form.action = "/api/preview";
  form.rel = "noopener";
  for (const [name,value] of Object.entries({path,token})) {
    const field = document.createElement("input");
    field.type = "hidden";
    field.name = name;
    field.value = value;
    form.append(field);
  }
  document.body.append(form);
  form.submit();
  form.remove();
}
/**
 * Reliably triggers a real "save file" download for a same-app API
 * URL, regardless of browser or PDF-viewer quirks.
 *
 * Why this exists: a plain `<a href="...">` pointing at the backend
 * (a different origin/port than the frontend) is not reliable for
 * downloading - browsers largely ignore the `download` attribute
 * for cross-origin links, and letting the browser's own built-in
 * PDF viewer handle it (Edge in particular) can leave the viewer's
 * own save button silently doing nothing.
 *
 * Fetching the bytes ourselves and handing them to the browser as a
 * blob sidesteps both problems entirely - it works the same way in
 * Edge, Chrome, and Firefox.
 */
export async function downloadFile(
  url: string,
  fallbackFilename: string
): Promise<void> {
  const response = await fetch(url);

  if (!response.ok) {
    throw new Error(
      `Failed to download file (${response.status}).`
    );
  }

  // Prefer the filename the server actually generated (it encodes
  // PR number / reference / location / subject) over the fallback.
  const disposition = response.headers.get(
    "content-disposition"
  );

  let filename = fallbackFilename;

  if (disposition) {
    const match = disposition.match(
      /filename="?([^"]+)"?/
    );

    if (match && match[1]) {
      filename = match[1];
    }
  }

  const blob = await response.blob();
  const blobUrl = URL.createObjectURL(blob);

  const link = document.createElement("a");
  link.href = blobUrl;
  link.download = filename;

  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);

  URL.revokeObjectURL(blobUrl);
}
