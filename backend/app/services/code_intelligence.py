import ast
from dataclasses import dataclass, field


@dataclass
class SymbolInfo:
    name: str
    kind: str  # 'function' | 'async_function' | 'class' | 'method'
    start_line: int
    end_line: int
    parent: str | None = None


@dataclass
class SyntaxIssue:
    line: int
    column: int
    message: str


@dataclass
class FileAnalysis:
    path: str
    language: str
    parser_supported: bool
    symbols: list[SymbolInfo] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    syntax_issues: list[SyntaxIssue] = field(default_factory=list)


class BaseCodeParser:
    """Language-independent parser interface."""

    language: str = "plaintext"

    def analyze(self, path: str, content: str) -> FileAnalysis:
        return FileAnalysis(path=path, language=self.language, parser_supported=False)


class PythonAstParser(BaseCodeParser):
    """Python AST analyzer extracting functions, classes, methods, imports, and syntax errors."""

    language = "python"

    def analyze(self, path: str, content: str) -> FileAnalysis:
        analysis = FileAnalysis(path=path, language="python", parser_supported=True)
        try:
            tree = ast.parse(content, filename=path)
        except SyntaxError as exc:
            analysis.syntax_issues.append(
                SyntaxIssue(
                    line=exc.lineno or 1,
                    column=exc.offset or 1,
                    message=exc.msg,
                )
            )
            return analysis

        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    analysis.imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                names = ", ".join(a.name for a in node.names)
                analysis.imports.append(f"{mod}: {names}" if mod else names)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                kind = "async_function" if isinstance(node, ast.AsyncFunctionDef) else "function"
                analysis.symbols.append(
                    SymbolInfo(
                        name=node.name,
                        kind=kind,
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno) or node.lineno,
                    )
                )
            elif isinstance(node, ast.ClassDef):
                analysis.symbols.append(
                    SymbolInfo(
                        name=node.name,
                        kind="class",
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno) or node.lineno,
                    )
                )
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        analysis.symbols.append(
                            SymbolInfo(
                                name=item.name,
                                kind="method",
                                start_line=item.lineno,
                                end_line=getattr(item, "end_lineno", item.lineno) or item.lineno,
                                parent=node.name,
                            )
                        )
        return analysis


class JsTsParserPlaceholder(BaseCodeParser):
    """Extensible parser interface placeholder for JavaScript/TypeScript."""

    def __init__(self, language: str) -> None:
        self.language = language


_PYTHON_PARSER = PythonAstParser()


def analyze_source_file(path: str, content: str, language: str | None = None) -> FileAnalysis:
    lower = path.lower()
    if lower.endswith(".py") or language == "python":
        return _PYTHON_PARSER.analyze(path, content)
    if lower.endswith((".ts", ".tsx")):
        return JsTsParserPlaceholder("typescript").analyze(path, content)
    if lower.endswith((".js", ".jsx", ".mjs", ".cjs")):
        return JsTsParserPlaceholder("javascript").analyze(path, content)
    return BaseCodeParser().analyze(path, content)
