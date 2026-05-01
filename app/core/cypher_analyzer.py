import re
from dataclasses import dataclass, field
from typing import List

from antlr4 import CommonTokenStream, InputStream, ParseTreeWalker

from app.core.antlr4.CypherLexer import CypherLexer
from app.core.antlr4.CypherParser import CypherParser
from app.core.antlr4.CypherParserListener import CypherParserListener


NODE_PATTERN_RE = re.compile(
    r"\((?P<variable>[A-Za-z_][A-Za-z0-9_]*)\s*(?P<labels>(?::[A-Za-z_][A-Za-z0-9_]*)+)[^)]*\)"
)
UNSUPPORTED_KEYWORDS_RE = re.compile(
    r"\b(OPTIONAL\s+MATCH|CALL|UNION|LOAD\s+CSV|FOREACH|USE|PERIODIC\s+COMMIT)\b",
    flags=re.IGNORECASE,
)
WRITE_BOUNDARY_RE = re.compile(
    r"\b(RETURN|SET|REMOVE|DELETE|DETACH\s+DELETE)\b",
    flags=re.IGNORECASE,
)


@dataclass
class QueryTarget:
    variable: str
    label: str
    labels: List[str] = field(default_factory=list)


@dataclass
class QueryAnalysis:
    raw_query: str
    action: str
    targets: List[QueryTarget]
    labels: List[str]
    supported: bool
    blocked_reason: str | None = None


class CypherLabelListener(CypherParserListener):
    def __init__(self):
        self.labels = set()

    def enterNodeLabels(self, ctx: CypherParser.NodeLabelsContext):
        text = ctx.getText()
        if text:
            labels = [label for label in text.split(":") if label]
            for label in labels:
                self.labels.add(label)


class CypherAnalyzer:
    def analyze(self, raw_query: str) -> QueryAnalysis:
        targets = self.extract_targets(raw_query)
        action = self.classify_action(raw_query)
        labels = [target.label for target in targets]

        if UNSUPPORTED_KEYWORDS_RE.search(raw_query):
            return QueryAnalysis(
                raw_query=raw_query,
                action=action,
                targets=targets,
                labels=labels,
                supported=False,
                blocked_reason="Unsupported Cypher construct",
            )

        if not targets:
            return QueryAnalysis(
                raw_query=raw_query,
                action=action,
                targets=targets,
                labels=labels,
                supported=False,
                blocked_reason="Cypher query has no explicitly labeled target nodes",
            )

        return QueryAnalysis(
            raw_query=raw_query,
            action=action,
            targets=targets,
            labels=labels,
            supported=True,
        )

    def classify_action(self, raw_query: str) -> str:
        normalized = re.sub(r"\s+", " ", raw_query).strip().upper()
        if re.search(r"\b(DETACH\s+DELETE|DELETE)\b", normalized):
            return "DELETE"
        if re.search(r"\b(SET|REMOVE)\b", normalized):
            return "UPDATE"
        if re.search(r"\b(CREATE|MERGE)\b", normalized):
            return "CREATE"
        return "READ"

    def extract_targets(self, raw_query: str) -> List[QueryTarget]:
        targets = []
        for match in NODE_PATTERN_RE.finditer(raw_query):
            labels = [label for label in match.group("labels").split(":") if label]
            if labels:
                targets.append(
                    QueryTarget(
                        variable=match.group("variable"),
                        label=labels[0],
                        labels=labels,
                    )
                )
        return targets

    def extract_labels_with_antlr(self, raw_query: str) -> List[str]:
        try:
            input_stream = InputStream(raw_query)
            lexer = CypherLexer(input_stream)
            stream = CommonTokenStream(lexer)
            parser = CypherParser(stream)
            tree = parser.script()

            listener = CypherLabelListener()
            walker = ParseTreeWalker()
            walker.walk(listener, tree)

            return list(listener.labels)
        except Exception as e:
            print(f"[CypherAnalyzer] Ошибка парсинга: {e}")
            return []
