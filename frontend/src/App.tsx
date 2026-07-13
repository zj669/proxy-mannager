import { useEffect, useState, type FormEvent } from "react";
import {
  createOrchestration,
  deleteNode,
  deleteOrchestration,
  getOrchestration,
  getNode,
  importNode,
  listNodes,
  listOrchestrations,
  patchNode,
  previewOrchestration,
  rotateToken,
  updateOrchestration,
} from "./api";
import type { Orchestration, Preview, ProxyNode } from "./types";

type Notice = { type: "success" | "error"; text: string } | null;

const isChainNode = (node: ProxyNode) => node.kind === "chain";

export function App() {
  const [nodes, setNodes] = useState<ProxyNode[]>([]);
  const [orchestrations, setOrchestrations] = useState<Orchestration[]>([]);
  const [uri, setUri] = useState("");
  const [chainName, setChainName] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [detailNode, setDetailNode] = useState<ProxyNode | null>(null);
  const [notice, setNotice] = useState<Notice>(null);
  const [loading, setLoading] = useState(true);

  const refresh = async () => {
    setLoading(true);
    try {
      const [nodeRows, chainRows] = await Promise.all([listNodes(), listOrchestrations()]);
      setNodes(nodeRows);
      setOrchestrations(chainRows);
    } catch (error) {
      setNotice({ type: "error", text: error instanceof Error ? error.message : "加载失败" });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void refresh();
  }, []);

  const handleImport = async (event: FormEvent) => {
    event.preventDefault();
    if (!uri.trim()) return;
    try {
      const result = await importNode(uri.trim());
      setUri("");
      setNotice({ type: "success", text: result.created ? "节点已导入" : "节点已存在，未重复创建" });
      await refresh();
    } catch (error) {
      setNotice({ type: "error", text: error instanceof Error ? error.message : "节点导入失败" });
    }
  };

  const toggleSelected = (id: string) => {
    setSelected((current) => (current.includes(id) ? current.filter((item) => item !== id) : [...current, id]));
  };

  const moveSelected = (index: number, direction: -1 | 1) => {
    const target = index + direction;
    if (target < 0 || target >= selected.length) return;
    setSelected((current) => {
      const next = [...current];
      [next[index], next[target]] = [next[target], next[index]];
      return next;
    });
  };

  const editChain = async (id: string) => {
    try {
      const chain = await getOrchestration(id);
      setEditingId(chain.id);
      setChainName(chain.name);
      setSelected(chain.nodes.map((node) => node.id));
      setPreview(await previewOrchestration(id));
      setNotice({ type: "success", text: "已载入编排，可以调整节点顺序" });
    } catch (error) {
      setNotice({ type: "error", text: error instanceof Error ? error.message : "编排加载失败" });
    }
  };

  const saveChain = async () => {
    if (!chainName.trim() || selected.length === 0) {
      setNotice({ type: "error", text: "请输入编排名称并至少选择一个节点" });
      return;
    }
    try {
      const wasEditing = editingId !== null;
      const saved = editingId
        ? await updateOrchestration(editingId, { name: chainName.trim(), node_ids: selected })
        : await createOrchestration({ name: chainName.trim(), node_ids: selected });
      const savedId = saved.id;
      const rotated = editingId ? await rotateToken(savedId) : null;
      const tokenUrl = rotated?.subscription_url ?? saved.subscription_url ?? preview?.subscription_url ?? null;
      setChainName("");
      setEditingId(null);
      setSelected([]);
      const nextPreview = await previewOrchestration(savedId);
      setPreview({ ...nextPreview, subscription_url: tokenUrl });
      setNotice({ type: "success", text: wasEditing ? "多跳节点已更新" : "多跳节点已保存并加入节点库" });
      await refresh();
    } catch (error) {
      setNotice({ type: "error", text: error instanceof Error ? error.message : "编排保存失败" });
    }
  };

  const copy = async (value: string) => {
    await navigator.clipboard.writeText(value);
    setNotice({ type: "success", text: "已复制到剪贴板" });
  };

  const openNodeDetail = async (id: string) => {
    try {
      setDetailNode(await getNode(id));
    } catch (error) {
      setNotice({ type: "error", text: error instanceof Error ? error.message : "节点详情加载失败" });
    }
  };

  return (
    <main className="shell">
      <header className="hero">
        <div>
          <p className="eyebrow">MIHOMO CONTROL PLANE</p>
          <h1>Proxy Manager</h1>
          <p className="subtitle">存储多协议节点，编排多跳链路，生成 Clash Meta / Mihomo 订阅。</p>
        </div>
        <div className="hero-badge">API + WEB UI<br /><span>Docker Ready</span></div>
      </header>

      {notice && <div className={`notice ${notice.type}`}>{notice.text}</div>}

      <section className="grid two-columns">
        <article className="card import-card">
          <div className="section-heading"><div><span className="step">01</span><h2>导入代理节点</h2></div><span className="count">{nodes.length} NODES</span></div>
          <p className="muted">粘贴 `vless://` 或 `hysteria2://` 分享链接，协议参数会被解析并保存为结构化节点。</p>
          <form onSubmit={handleImport} className="stack">
            <textarea id="node-uri" name="node-uri" value={uri} onChange={(event) => setUri(event.target.value)} placeholder="vless://uuid@server:port?... 或 hysteria2://password@server:port?..." rows={5} />
            <button className="primary" type="submit">导入节点</button>
          </form>
        </article>

        <article className="card chain-card">
          <div className="section-heading"><div><span className="step">02</span><h2>编排多跳链路</h2></div><span className="count">{selected.length} HOPS</span></div>
          <p className="muted">顺序为客户端入口 → 中继 → 出口。保存后会作为多跳节点进入节点库，也可以被其他链路复用。</p>
          <input id="chain-name" name="chain-name" value={chainName} onChange={(event) => setChainName(event.target.value)} placeholder="例如：欧洲三跳链路" />
          <div className="selected-list">
            {selected.length === 0 && <div className="empty-inline">从下方节点列表选择节点</div>}
            {selected.map((id, index) => {
              const node = nodes.find((item) => item.id === id);
              if (!node) return null;
              return <div className="selected-row" key={id}><span className="order">{String(index + 1).padStart(2, "0")}</span><span>{node.name}</span><small>{index === 0 ? "入口" : index === selected.length - 1 ? "出口" : "中继"}</small><button onClick={() => moveSelected(index, -1)} disabled={index === 0} type="button">↑</button><button onClick={() => moveSelected(index, 1)} disabled={index === selected.length - 1} type="button">↓</button></div>;
            })}
          </div>
          <button className="primary" onClick={() => void saveChain()} type="button">{editingId ? "保存多跳节点修改" : "保存多跳节点并生成订阅"}</button>
        </article>
      </section>

      <section className="card nodes-card">
        <div className="section-heading"><div><span className="step">03</span><h2>节点库</h2></div><button className="ghost" onClick={() => void refresh()} type="button">刷新</button></div>
        {loading ? <div className="empty-state">正在加载节点库…</div> : nodes.length === 0 ? <div className="empty-state">还没有节点，先导入一个 VLESS 或 Hysteria2 链接。</div> : <div className="node-list">{nodes.map((node) => <div className={`node-row ${node.enabled ? "" : "disabled"}`} key={node.id}><label className="node-select"><input type="checkbox" checked={selected.includes(node.id)} onChange={() => toggleSelected(node.id)} disabled={!node.enabled} /><span className="checkmark" /></label><div className="node-main"><button className="node-name-button" onClick={() => void openNodeDetail(node.id)} type="button">{node.name}</button><span>{isChainNode(node) ? `多跳链路 · ${node.hop_count ?? 0} 跳` : `${node.protocol.toUpperCase()} · ${node.server}:${node.port}`}</span></div><span className="status"><i />{node.enabled ? "可用" : "含禁用节点"}</span>{isChainNode(node) ? <><button className="icon-button" onClick={() => void editChain(node.chain_id ?? node.id)} type="button">编辑</button><button className="danger-button" onClick={() => { if (window.confirm("确定删除这个多跳节点吗？")) void deleteOrchestration(node.chain_id ?? node.id).then(refresh).catch((error: Error) => setNotice({ type: "error", text: error.message })); }} type="button">删除</button></> : <><button className="icon-button" title={node.enabled ? "禁用" : "启用"} onClick={() => void patchNode(node.id, { enabled: !node.enabled }).then(refresh)} type="button">{node.enabled ? "停用" : "启用"}</button><button className="danger-button" onClick={() => { if (window.confirm("确定删除此节点吗？")) void deleteNode(node.id).then(refresh).catch((error: Error) => setNotice({ type: "error", text: error.message })); }} type="button">删除</button></>}</div>)}</div>}
        {detailNode && <div className="detail-panel"><div className="section-heading"><div><span className="step">DETAIL</span><h2>{detailNode.name}</h2></div><button className="ghost" onClick={() => setDetailNode(null)} type="button">关闭</button></div>{isChainNode(detailNode) ? <div className="detail-grid"><span>类型<strong>多跳节点</strong></span><span>跳数<strong>{detailNode.hop_count ?? 0} 跳</strong></span><span>状态<strong>{detailNode.enabled ? "可用" : "含禁用节点"}</strong></span></div> : <><div className="detail-grid"><span>协议<strong>{detailNode.protocol}</strong></span><span>服务器<strong>{detailNode.server}:{detailNode.port}</strong></span><span>认证<strong>已保存</strong></span><span>安全<strong>{detailNode.security ?? "none"}</strong></span><span>SNI<strong>{detailNode.sni ?? "未设置"}</strong></span><span>Flow<strong>{detailNode.flow ?? "未设置"}</strong></span><span>Fingerprint<strong>{detailNode.client_fingerprint ?? "未设置"}</strong></span></div>{detailNode.source_uri && <div className="source-row"><code>{detailNode.source_uri}</code><button className="ghost" onClick={() => void copy(detailNode.source_uri!)} type="button">复制原始链接</button></div>}</>}</div>}
      </section>

      <section className="grid two-columns bottom-grid">
        <article className="card"><div className="section-heading"><div><span className="step">04</span><h2>已保存多跳节点</h2></div><span className="count">{orchestrations.length} CHAINS</span></div>{orchestrations.length === 0 ? <div className="empty-state">保存多跳链路后会同时进入上方节点库。</div> : <div className="chain-list">{orchestrations.map((chain) => <div className="chain-row" key={chain.id}><div><strong>{chain.name}</strong><span>{chain.nodes.length} 跳 · {chain.token_hint}</span></div><button className="ghost" onClick={() => void editChain(chain.id)} type="button">编辑</button><button className="ghost" onClick={() => void previewOrchestration(chain.id).then((next) => setPreview(next)).catch((error: Error) => setNotice({ type: "error", text: error.message }))} type="button">预览</button><button className="ghost" onClick={() => void rotateToken(chain.id).then(async (token) => { const next = await previewOrchestration(chain.id); setPreview({ ...next, subscription_url: token.subscription_url }); setNotice({ type: "success", text: "订阅 Token 已轮换" }); }).catch((error: Error) => setNotice({ type: "error", text: error.message }))} type="button">新地址</button><button className="danger-button" onClick={() => void deleteOrchestration(chain.id).then(refresh)} type="button">删除</button></div>)}</div>}</article>
        <article className="card preview-card"><div className="section-heading"><div><span className="step">05</span><h2>订阅预览</h2></div><span className="format-tag">YAML</span></div>{preview ? <><div className="subscription-url"><span>{preview.subscription_url ?? "保存编排后生成订阅 Token"}</span><button className="ghost" onClick={() => preview.subscription_url && void copy(preview.subscription_url)} type="button">复制地址</button></div><pre>{preview.yaml}</pre><button className="primary" onClick={() => void copy(preview.yaml)} type="button">复制 YAML</button></> : <div className="empty-state">选择或保存一个编排后查看 Mihomo YAML。</div>}</article>
      </section>
    </main>
  );
}
