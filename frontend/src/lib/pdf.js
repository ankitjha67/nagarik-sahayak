// Shared PDF persistence for the app. A classic anchor download works on the
// web but is a no-op inside the Android WebView (no download handler), so on
// native we write the file with Capacitor Filesystem to the Documents folder
// (Cache as a fallback). Single and bulk downloads both go through here so the
// behaviour is identical everywhere: the citizen always ends up with the file
// saved to Documents, not left in a transient share sheet.
import { Capacitor } from "@capacitor/core";
import { Filesystem, Directory } from "@capacitor/filesystem";
import { Share } from "@capacitor/share";

function _blobToBase64(blob) {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onloadend = () => resolve(String(r.result).split(",")[1] || "");
    r.onerror = reject;
    r.readAsDataURL(blob);
  });
}

// Persist a PDF (or zip) blob. Returns { fileName, uri, saved }.
//  - web: triggers the classic anchor download.
//  - native: writes to Documents (falls back to Cache), and only opens the
//    share sheet when openShare is explicitly requested (e.g. a zip the user
//    may want to forward). Single-form saves default to Documents silently.
export async function savePdf(blob, fileName, { openShare = false } = {}) {
  if (!Capacitor.isNativePlatform()) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = fileName;
    a.style.display = "none";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    return { fileName, uri: null, saved: true };
  }
  const data = await _blobToBase64(blob);
  let uri;
  try {
    const w = await Filesystem.writeFile({ path: fileName, data, directory: Directory.Documents, recursive: true });
    uri = w.uri;
  } catch (e) {
    const w = await Filesystem.writeFile({ path: fileName, data, directory: Directory.Cache, recursive: true });
    uri = w.uri;
  }
  if (openShare) {
    try {
      await Share.share({ title: fileName, url: uri });
    } catch { /* share dismissed; the file is already saved */ }
  }
  return { fileName, uri, saved: true };
}

export function isNativePlatform() {
  return Capacitor.isNativePlatform();
}
