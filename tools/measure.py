"""Compare the shipped prompts with a plain English rendering (requires tiktoken)."""
import tiktoken

from prompts import load_prompts

ENC = tiktoken.get_encoding("o200k_base")


def count(text):
    return len(ENC.encode(text))


def show(label, plain, dsl):
    print(f"{label:16} {plain:5} {dsl:5} {(plain-dsl)/plain:7.1%}")


def main():
    pairs = load_prompts()
    first = next(iter(pairs.values()))
    common, agents = first["before"][0], first["dsl"][0]
    skills = {name: pair["dsl"][1] for name, pair in pairs.items()}
    print(f"{ENC.name:16} plain   DSL savings")
    show("AGENTS.md", count(common), count(agents))
    plain_files = {}
    headers = {}
    for name, text in sorted(skills.items()):
        headers[name] = text.split("\n---\n", 1)[0] + "\n---\n"
        plain_files[name] = pairs[name]["before"][1]
        show(name, count(plain_files[name]), count(text))
    show("all files", count(common) + sum(map(count, plain_files.values())),
         count(agents) + sum(map(count, skills.values())))
    print("\nAGENTS.md + all headers + one body (estimate)")
    for name in sorted(skills):
        other = sum(count(header) for key, header in headers.items() if key != name)
        show(name, count(common) + other + count(plain_files[name]),
             count(agents) + other + count(skills[name]))


if __name__ == "__main__":
    main()
