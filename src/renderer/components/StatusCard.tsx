import type { BoundWindowInfo, RecognizedData, RuntimeSnapshot } from "@shared/types";

interface StatusCardProps {
  snapshot: RuntimeSnapshot;
  recognizedData: RecognizedData;
}

function renderList(title: string, items: string[]) {
  return (
    <div className="status-list">
      <p className="status-label">{title}</p>
      <div className="status-tags">
        {items.length === 0 ? <span className="muted">暂无</span> : null}
        {items.map((item) => (
          <span className="status-tag" key={`${title}-${item}`}>
            {item}
          </span>
        ))}
      </div>
    </div>
  );
}

function renderWindowInfo(boundWindow: BoundWindowInfo | null) {
  if (!boundWindow) {
    return <span className="muted">未绑定窗口</span>;
  }
  return (
    <>
      <strong>{boundWindow.title || "未命名窗口"}</strong>
      {boundWindow.rect ? (
        <span className="muted">
          {boundWindow.rect.width} x {boundWindow.rect.height}
        </span>
      ) : null}
    </>
  );
}

export function StatusCard({ snapshot, recognizedData }: StatusCardProps) {
  return (
    <section className="glass-card status-card">
      <div className="section-header">
        <div>
          <p className="eyebrow">运行状态</p>
          <h3>{snapshot.lastDecision}</h3>
        </div>
        <span className={`phase-badge phase-${snapshot.phase}`}>{snapshot.phase}</span>
      </div>
      <div className="status-grid">
        <div>
          <p className="status-label">当前窗口</p>
          <div className="window-title">{renderWindowInfo(snapshot.boundWindow)}</div>
        </div>
        <div>
          <p className="status-label">循环次数</p>
          <strong>{snapshot.cycles}</strong>
        </div>
        <div>
          <p className="status-label">成功次数</p>
          <strong>{snapshot.successes}</strong>
        </div>
        <div>
          <p className="status-label">已刷新投资环境</p>
          <strong>{snapshot.refreshed ? "是" : "否"}</strong>
        </div>
      </div>
      <div className="status-panels">
        {renderList("竞争对手", recognizedData.competitors)}
        {renderList("敌人词缀", recognizedData.affixes)}
        {renderList("投资环境", recognizedData.environments)}
      </div>
    </section>
  );
}

