import { Handle, Position, type NodeProps } from "@xyflow/react";

export interface PostNodeData {
  title: string;
  treeType: "administrative" | "political";
  cadre: string | null;
  currentPersonId: number | null;
  currentPersonName: string | null;
  hasMoreChildren: boolean;
  [key: string]: unknown;
}

export default function PostNode({ data }: NodeProps) {
  const d = data as PostNodeData;
  const isAdmin = d.treeType === "administrative";

  return (
    <div
      className={`post-node ${isAdmin ? "post-node--admin" : "post-node--political"}`}
      role="button"
      tabIndex={0}
    >
      <Handle type="target" position={Position.Top} />
      <div className="post-node__title">{d.title}</div>
      <div className="post-node__person">
        {d.currentPersonName ?? "Vacant / unknown (no tenure record)"}
      </div>
      {d.cadre && d.cadre !== "not_applicable" && (
        <div className="post-node__badge">{d.cadre}</div>
      )}
      {d.hasMoreChildren && <div className="post-node__more">+ more below (click to expand)</div>}
      <Handle type="source" position={Position.Bottom} />
    </div>
  );
}
