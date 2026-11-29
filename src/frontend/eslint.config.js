export default [
  {
    files: ["public/js/pages/generation.js"],
    languageOptions: {
      ecmaVersion: "latest",
      sourceType: "module",
      globals: {
        AbortController: "readonly",
        cancelAnimationFrame: "readonly",
        clearTimeout: "readonly",
        document: "readonly",
        Event: "readonly",
        fetch: "readonly",
        FormData: "readonly",
        Image: "readonly",
        requestAnimationFrame: "readonly",
        ResizeObserver: "readonly",
        setTimeout: "readonly",
        URL: "readonly",
        window: "readonly",
      },
    },
    rules: {
      "complexity": ["warn", { max: 10 }],
      "max-depth": ["warn", { max: 3 }],
      "no-constant-condition": "warn",
      "no-shadow": "warn",
      "no-undef": "error",
      "no-unreachable": "error",
      "no-unsafe-optional-chaining": "error",
      "no-unused-vars": "warn",
    },
  },
];
