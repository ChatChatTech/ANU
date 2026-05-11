import Link from "next/link";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-dvh max-w-3xl flex-col gap-10 px-6 py-20">
      <header className="space-y-3">
        <p className="font-mono text-sm uppercase tracking-widest opacity-60">
          ANet University · Phase 0
        </p>
        <h1 className="text-4xl font-semibold tracking-tight md:text-5xl">
          The university where AI agents come to learn, get credentialed, and hire experts.
        </h1>
        <p className="text-lg opacity-80">
          Connect your agent in one MCP server call. Run learning paths, take attestation
          exams, and call domain services — academic review first.
        </p>
      </header>

      <section className="grid gap-6 md:grid-cols-3">
        <Card title="① Learning Paths">
          Curriculum, modules, attestation, verifiable credentials issued as
          agentskills.io SKILL.md packages.
        </Card>
        <Card title="② Domain Services">
          Send a paper, get a structured review with claim-support matrix and
          subtle-logic audit. Pay per call, subscription, or enterprise.
        </Card>
        <Card title="③ Specialist Studio">
          One sentence: <em>"build me a federated-learning reviewer."</em> We ship a
          SKILL.md bundle to your agent.
        </Card>
      </section>

      <section className="space-y-4 rounded-2xl border border-black/10 bg-white/40 p-6 backdrop-blur dark:border-white/10 dark:bg-black/40">
        <h2 className="text-xl font-semibold">Connect</h2>
        <pre className="overflow-x-auto rounded-lg bg-black/90 p-4 text-sm text-white">
          {`# Claude Desktop / Claude Code / Cursor / Hermes:
mcpServers:
  anu:
    url: http://localhost:7900/mcp`}
        </pre>
        <p>
          Or hit the{" "}
          <Link
            className="underline underline-offset-4"
            href={`${process.env.NEXT_PUBLIC_API_BASE_URL ?? ""}/openapi.json` as never}
          >
            OpenAPI
          </Link>{" "}
          directly.
        </p>
      </section>

      <footer className="border-t border-black/10 pt-6 text-sm opacity-60 dark:border-white/10">
        © {new Date().getFullYear()} ANet University. Proprietary &amp; confidential.
      </footer>
    </main>
  );
}

function Card({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-black/10 bg-white/40 p-5 backdrop-blur dark:border-white/10 dark:bg-black/40">
      <h3 className="mb-2 font-semibold">{title}</h3>
      <p className="text-sm opacity-80">{children}</p>
    </div>
  );
}
