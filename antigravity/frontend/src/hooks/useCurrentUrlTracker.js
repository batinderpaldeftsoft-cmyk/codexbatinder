import { useEffect, useState } from "react";

export function useCurrentUrlTracker() {
  const [currentUrl, setCurrentUrl] = useState(window.location.pathname);

  useEffect(() => {
    const refresh = () => setCurrentUrl(window.location.pathname);

    window.addEventListener("popstate", refresh);

    const push = history.pushState;
    const replace = history.replaceState;

    history.pushState = function wrappedPushState(...args) {
      const result = push.apply(this, args);
      refresh();
      return result;
    };

    history.replaceState = function wrappedReplaceState(...args) {
      const result = replace.apply(this, args);
      refresh();
      return result;
    };

    return () => {
      window.removeEventListener("popstate", refresh);
      history.pushState = push;
      history.replaceState = replace;
    };
  }, []);

  return currentUrl;
}
