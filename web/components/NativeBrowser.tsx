"use client";

import { useEffect, useMemo, useRef, useState } from "react";

interface Param {
  name: string;
  type: string;
  description: string;
}

interface BuildEntry {
  rva: string;
  pe_timestamp: number;
}

interface Example {
  lang: string;
  code: string;
}

interface NativeEntry {
  h: string;
  n: string;
  ns: string;
  c: string;
  v: boolean;
  r: string;
  ac: number | null;
  rc: number | null;
  p: Param[];
  b: Record<string, BuildEntry>;
  s: string;
  d: string;
  rd: string;
  no: string;
  ex: Example[];
  t: string[];
}

interface DatabasePayload {
  meta: {
    build: string;
    build_info: {
      platform: string;
      version: string;
      pe_timestamp: number;
    };
    total: number;
    verified: number;
    named: number;
    documented: number;
    with_evidence: number;
    confidence: Record<string, number>;
  };
  namespaces: string[];
  natives: NativeEntry[];
}

interface NamespaceStat {
  namespace: string;
  total: number;
  verified: number;
}

interface StatsPayload {
  namespaces: NamespaceStat[];
}

type ConfFilter =
  | "ALL"
  | "verified"
  | "corroborated"
  | "inferred"
  | "guide"
  | "unnamed";

const PAGE_SIZE = 50;
const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

const CONF_FILTERS: { id: ConfFilter; label: string }[] = [
  { id: "ALL", label: "All" },
  { id: "verified", label: "Verified" },
  { id: "corroborated", label: "Corroborated" },
  { id: "inferred", label: "Inferred" },
  { id: "guide", label: "Guide" },
  { id: "unnamed", label: "Unnamed" },
];

function confGroup(conf: string): ConfFilter {
  if (conf.startsWith("verified-")) return "verified";
  if (conf === "corroborated") return "corroborated";
  if (conf.startsWith("inferred-")) return "inferred";
  if (conf.startsWith("guide")) return "guide";
  return "unnamed";
}

function badgeClass(conf: string): string {
  if (conf === "verified-deny") return "badge badge-deny";
  const g = confGroup(conf);
  if (g === "verified") return "badge badge-verified";
  if (g === "corroborated") return "badge badge-corroborated";
  if (g === "inferred") return "badge badge-inferred";
  return "badge";
}

function cppSig(e: NativeEntry): string {
  return `${e.r} ${e.n}(${e.p.map((p) => `${p.type} ${p.name}`).join(", ")})`;
}

function luaCall(e: NativeEntry): string {
  return `${e.ns}.${e.n}(${e.p.map((p) => p.name).join(", ")})`;
}

export default function NativeBrowser() {
  const [db, setDb] = useState<DatabasePayload | null>(null);
  const [stats, setStats] = useState<StatsPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [namespace, setNamespace] = useState("ALL");
  const [confFilter, setConfFilter] = useState<ConfFilter>("ALL");
  const [limit, setLimit] = useState(PAGE_SIZE);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const searchRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      fetch(`${BASE_PATH}/data/natives.json`).then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json() as Promise<DatabasePayload>;
      }),
      fetch(`${BASE_PATH}/data/stats.json`).then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json() as Promise<StatsPayload>;
      }),
    ])
      .then(([dbData, statsData]) => {
        if (!active) return;
        setDb(dbData);
        setStats(statsData);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === "/" && document.activeElement !== searchRef.current) {
        ev.preventDefault();
        searchRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const filtered = useMemo(() => {
    if (!db) return [];
    const q = query.trim().toLowerCase();
    return db.natives.filter((e) => {
      if (namespace !== "ALL" && e.ns !== namespace) return false;
      if (confFilter !== "ALL" && confGroup(e.c) !== confFilter) return false;
      if (!q) return true;
      if (
        e.n.toLowerCase().includes(q) ||
        e.h.toLowerCase().includes(q) ||
        e.ns.toLowerCase().includes(q) ||
        e.d.toLowerCase().includes(q) ||
        e.no.toLowerCase().includes(q) ||
        e.rd.toLowerCase().includes(q) ||
        e.t.some((t) => t.toLowerCase().includes(q))
      ) {
        return true;
      }
      return Object.values(e.b).some((b) => b.rva.toLowerCase().includes(q));
    });
  }, [db, query, namespace, confFilter]);

  const visible = useMemo(() => filtered.slice(0, limit), [filtered, limit]);

  function handleCopy(key: string, text: string) {
    navigator.clipboard
      .writeText(text)
      .then(() => {
        setCopiedKey(key);
        setTimeout(() => setCopiedKey((cur) => (cur === key ? null : cur)), 900);
      })
      .catch(() => {});
  }

  function resetLimit() {
    setLimit(PAGE_SIZE);
  }

  return (
    <>
      <header className="header">
        <div className="brand">
          <span className="brand-name">GTA VI NativeDB</span>
          <span className="brand-meta">
            {db
              ? `${db.meta.build_info.platform} ${db.meta.build_info.version}`
              : "loading…"}
          </span>
        </div>
        <div className="search-box">
          <input
            ref={searchRef}
            className="search-input"
            type="search"
            value={query}
            placeholder="Search name, hash, RVA, or namespace"
            onChange={(e) => {
              setQuery(e.target.value);
              resetLimit();
            }}
          />
          <span className="search-kbd">/</span>
        </div>
      </header>

      <div className="shell">
        <aside className="sidebar">
          <div className="side-group">
            <p className="side-label">Confidence</p>
            <ul className="filter-list">
              {CONF_FILTERS.map((f) => (
                <li key={f.id}>
                  <button
                    type="button"
                    className={`nav-btn${confFilter === f.id ? " active" : ""}`}
                    onClick={() => {
                      setConfFilter(f.id);
                      resetLimit();
                    }}
                  >
                    <span>{f.label}</span>
                    {db && f.id === "ALL" && (
                      <span className="nav-count">{db.meta.total}</span>
                    )}
                    {db && f.id === "verified" && (
                      <span className="nav-count">{db.meta.verified}</span>
                    )}
                    {db && f.id === "corroborated" && (
                      <span className="nav-count">
                        {db.meta.confidence.corroborated ?? 0}
                      </span>
                    )}
                  </button>
                </li>
              ))}
            </ul>
          </div>

          <div className="side-group">
            <p className="side-label">Namespaces</p>
            <ul className="ns-list">
              <li>
                <button
                  type="button"
                  className={`nav-btn mono${namespace === "ALL" ? " active" : ""}`}
                  onClick={() => {
                    setNamespace("ALL");
                    resetLimit();
                  }}
                >
                  <span>ALL</span>
                  <span className="nav-count">{db?.meta.total ?? "—"}</span>
                </button>
              </li>
              {stats?.namespaces.map((row) => (
                <li key={row.namespace}>
                  <button
                    type="button"
                    className={`nav-btn mono${namespace === row.namespace ? " active" : ""}`}
                    onClick={() => {
                      setNamespace(row.namespace);
                      resetLimit();
                    }}
                  >
                    <span>{row.namespace}</span>
                    <span className="nav-count">{row.total}</span>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </aside>

        <main className="main">
          {error && <div className="empty-state">Failed to load data: {error}</div>}
          {!error && !db && <div className="empty-state">Loading database…</div>}

          {db && (
            <>
              <div className="summary-row">
                <div className="summary-metrics">
                  <span>
                    <strong>{db.meta.total.toLocaleString()}</strong> natives
                  </span>
                  <span>
                    <strong>{db.meta.named.toLocaleString()}</strong> named
                  </span>
                  <span>
                    <strong>{db.meta.verified.toLocaleString()}</strong> verified
                  </span>
                  <span>
                    <strong>{db.meta.with_evidence.toLocaleString()}</strong> cited
                  </span>
                  <span>
                    <strong>{db.namespaces.length}</strong> namespaces
                  </span>
                </div>
                <span className="result-meta">
                  {filtered.length.toLocaleString()} matching
                </span>
              </div>

              {visible.length === 0 ? (
                <div className="empty-state">No natives match your filter.</div>
              ) : (
                <div className="list">
                  {visible.map((e) => {
                    const bKey = Object.keys(e.b)[0] ?? "";
                    const rva = bKey ? e.b[bKey].rva : "—";
                    const sig = cppSig(e);
                    const lua = luaCall(e);
                    return (
                      <article key={e.h} className="card">
                        <div className="card-head">
                          <div className="card-title">
                            <span className="ns-prefix">{e.ns}::</span>
                            <span className="card-name">{e.n}</span>
                            <span className={badgeClass(e.c)}>{e.c}</span>
                          </div>
                          <div className="actions">
                            <button
                              type="button"
                              className="btn"
                              onClick={() => handleCopy(`${e.h}-h`, e.h)}
                            >
                              {copiedKey === `${e.h}-h` ? "Copied" : "Hash"}
                            </button>
                            <button
                              type="button"
                              className="btn"
                              onClick={() => handleCopy(`${e.h}-cpp`, sig)}
                            >
                              {copiedKey === `${e.h}-cpp` ? "Copied" : "C++"}
                            </button>
                            <button
                              type="button"
                              className="btn"
                              onClick={() => handleCopy(`${e.h}-lua`, lua)}
                            >
                              {copiedKey === `${e.h}-lua` ? "Copied" : "Lua"}
                            </button>
                          </div>
                        </div>

                        <pre className="sig">{sig}</pre>

                        <div className="meta-line">
                          <span>hash {e.h}</span>
                          <span>rva {rva}</span>
                          <span>
                            cells {e.ac ?? "?"} → {e.rc ?? 0}
                          </span>
                        </div>

                        {e.d ? (
                          <p className="desc">{e.d}</p>
                        ) : (
                          <p className="desc empty">
                            No behavioral description yet.
                          </p>
                        )}
                        {e.rd && (
                          <p className="desc">
                            <span className="desc-label">Returns:</span> {e.rd}
                          </p>
                        )}
                        {e.no && <p className="note">{e.no}</p>}
                        {e.t.length > 0 && (
                          <div className="tags">
                            {e.t.map((tag) => (
                              <span className="tag" key={`${e.h}-tag-${tag}`}>
                                {tag}
                              </span>
                            ))}
                          </div>
                        )}

                        {e.p.length > 0 && (
                          <table className="params">
                            <thead>
                              <tr>
                                <th>Param</th>
                                <th>Type</th>
                                <th>Description</th>
                              </tr>
                            </thead>
                            <tbody>
                              {e.p.map((p, i) => (
                                <tr key={`${e.h}-${i}`}>
                                  <td className="mono">{p.name}</td>
                                  <td className="mono">{p.type}</td>
                                  <td>{p.description || "—"}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        )}

                        {e.ex.map((ex, i) => (
                          <div className="example" key={`${e.h}-ex-${i}`}>
                            <span className="ex-lang">{ex.lang}</span>
                            <pre className="sig">{ex.code}</pre>
                          </div>
                        ))}
                      </article>
                    );
                  })}
                </div>
              )}

              {visible.length < filtered.length && (
                <div className="pager">
                  <button
                    type="button"
                    className="btn btn-lg"
                    onClick={() => setLimit((n) => n + PAGE_SIZE)}
                  >
                    Show more ({(filtered.length - visible.length).toLocaleString()} left)
                  </button>
                </div>
              )}
            </>
          )}
        </main>
      </div>

      <footer className="footer">
        <span>
          Data:{" "}
          <a
            href="https://creativecommons.org/licenses/by/4.0/"
            target="_blank"
            rel="noopener noreferrer"
          >
            CC BY 4.0
          </a>{" "}
          · Tooling: MIT · Seed:{" "}
          <a
            href="https://github.com/0x000NULL/vicehook"
            target="_blank"
            rel="noopener noreferrer"
          >
            ViceHook
          </a>
        </span>
        <span>
          <a
            href="https://github.com/Snooozs/gta6-nativedb"
            target="_blank"
            rel="noopener noreferrer"
          >
            GitHub
          </a>
        </span>
      </footer>
    </>
  );
}
