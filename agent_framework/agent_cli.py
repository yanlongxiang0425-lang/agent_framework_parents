from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent_framework.business.material_classification.models import CompletionRequest
from agent_framework.business.material_classification.service import MaterialClassificationAgent


def main() -> None:
    parser = argparse.ArgumentParser(description="Enterprise Agent Framework CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create-kb")
    create.add_argument("--name", required=True)
    create.add_argument("--description", default="")

    import_cmd = sub.add_parser("import-excel")
    import_cmd.add_argument("--kb-id", required=True)
    import_cmd.add_argument("--file", required=True)
    import_cmd.add_argument("--source-type", default="material_knowledge")

    complete = sub.add_parser("complete")
    complete.add_argument("--kb-id", required=True)
    complete.add_argument("--template-file", required=True)
    complete.add_argument("--output-file", required=True)
    complete.add_argument("--limit", type=int, default=30)

    search = sub.add_parser("search")
    search.add_argument("--kb-id", required=True)
    search.add_argument("--query", required=True)
    search.add_argument("--top-k", type=int, default=5)

    args = parser.parse_args()
    agent = MaterialClassificationAgent()

    if args.command == "create-kb":
        print(json.dumps(agent.create_knowledge_base(args.name, args.description), ensure_ascii=False, indent=2))
    elif args.command == "import-excel":
        print(
            json.dumps(
                agent.import_excel(args.kb_id, Path(args.file), source_type=args.source_type),
                ensure_ascii=False,
                indent=2,
            )
        )
    elif args.command == "complete":
        result = agent.complete(
            CompletionRequest(
                kb_id=args.kb_id,
                template_file=Path(args.template_file),
                output_file=Path(args.output_file),
                limit=args.limit,
            )
        )
        print(
            json.dumps(
                {
                    "output": str(result.output),
                    "rows": result.rows,
                    "fields": result.fields,
                    "exceptions": result.exceptions,
                    "metrics": result.metrics,
                    "requires_human_intervention": result.requires_human_intervention,
                    "intervention_reasons": result.intervention_reasons,
                    "missing_fields": result.missing_fields,
                    "pipeline": result.pipeline,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    elif args.command == "search":
        print(json.dumps(agent.search(args.kb_id, args.query, args.top_k), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
