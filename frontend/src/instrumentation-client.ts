// Opt in locally with NEXT_PUBLIC_REACT_SCAN=1. Keep the profiler out of production.
if (process.env.NODE_ENV === "development" && process.env.NEXT_PUBLIC_REACT_SCAN === "1") {
  void import("react-scan").then(({ scan }) => scan({ enabled: true }));
}
