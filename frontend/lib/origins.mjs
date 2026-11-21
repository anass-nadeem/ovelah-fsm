/** @param {string} value @param {string} variable */
export function httpOrigin(value, variable) {
  try {
    const url = new URL(value);
    if ((url.protocol === "http:" || url.protocol === "https:") && url.pathname === "/" &&
        !url.username && !url.password && !url.search && !url.hash && !/[\s*\\]/.test(value)) {
      return url.origin;
    }
  } catch {
    // The exception below names the variable without printing its value.
  }
  throw new Error(variable + " must be an HTTP origin.");
}
