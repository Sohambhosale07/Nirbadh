// Local preview fallback for Windows workspaces where Node cannot spawn esbuild.
// Release builds still use vite.config.ts and the normal optimized Vite pipeline.
import { build } from "vite";
import ts from "typescript";

await build({
  configFile: false,
  resolve: { preserveSymlinks: true },
  esbuild: false,
  build: { target: "esnext", minify: false, cssMinify: false },
  plugins: [{
    name: "local-typescript",
    enforce: "pre",
    transform(source, id) {
      const code = source.replaceAll("process.env.NODE_ENV", '"production"');
      if (!/\.tsx?$/.test(id)) return code === source ? null : code;
      const { outputText } = ts.transpileModule(code, {
        fileName: id,
        compilerOptions: {
          jsx: ts.JsxEmit.ReactJSX,
          target: ts.ScriptTarget.ES2022,
          module: ts.ModuleKind.ESNext,
        },
      });
      return { code: outputText, map: null };
    },
  }],
});
