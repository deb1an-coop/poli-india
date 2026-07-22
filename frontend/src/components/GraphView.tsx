import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useEdgesState,
  useNodesState,
  type Node,
  type Edge,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { api } from "../api/client";
import type { SubtreeNode, TreeType } from "../api/types";
import { layoutForest } from "../lib/layout";
import PostNode from "./PostNode";

const nodeTypes = { postNode: PostNode };

function replaceChildrenInForest(
  trees: SubtreeNode[],
  targetId: number,
  children: SubtreeNode[]
): SubtreeNode[] {
  function replace(node: SubtreeNode): SubtreeNode {
    if (node.post_id === targetId) {
      return { ...node, children, has_more_children: false };
    }
    return { ...node, children: node.children.map(replace) };
  }
  return trees.map(replace);
}

interface Props {
  treeType: TreeType;
  rootPostId: number | null;
  onSelectPerson: (personId: number) => void;
  onRootLabel: (label: string | null) => void;
}

export default function GraphView({ treeType, rootPostId, onSelectPerson, onRootLabel }: Props) {
  // A *forest*, not a single tree: the political tree in particular has
  // several independent roots (PM, each state's CM, mayors, panchayat
  // heads) rather than one connected hierarchy -- see lib/layout.ts.
  const [trees, setTrees] = useState<SubtreeNode[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);

  const loadRoots = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      if (rootPostId !== null) {
        const subtree = await api.postSubtree(rootPostId, 3);
        setTrees([subtree]);
        onRootLabel(subtree.title);
        return;
      }
      const roots = await api.postRoots(treeType);
      if (roots.length === 0) {
        setTrees([]);
        onRootLabel(null);
        return;
      }
      const subtrees = await Promise.all(roots.map((r) => api.postSubtree(r.id, 3)));
      setTrees(subtrees);
      onRootLabel(
        subtrees.length === 1
          ? subtrees[0].title
          : `All top-level ${treeType} offices (${subtrees.length})`
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load hierarchy");
    } finally {
      setLoading(false);
    }
  }, [treeType, rootPostId, onRootLabel]);

  useEffect(() => {
    loadRoots();
  }, [loadRoots]);

  useEffect(() => {
    if (trees.length === 0) {
      setNodes([]);
      setEdges([]);
      return;
    }
    const { nodes: n, edges: e } = layoutForest(trees);
    setNodes(n);
    setEdges(e);
  }, [trees, setNodes, setEdges]);

  const handleNodeClick = useCallback(
    async (_: unknown, node: Node) => {
      const postId = Number(node.id);
      const data = node.data as { hasMoreChildren: boolean; currentPersonId: number | null };
      if (data.currentPersonId) {
        onSelectPerson(data.currentPersonId);
      }
      if (data.hasMoreChildren && trees.length > 0) {
        try {
          const deeper = await api.postSubtree(postId, 2);
          setTrees((prev) => replaceChildrenInForest(prev, postId, deeper.children));
        } catch {
          // Non-fatal: node stays collapsed if the deeper fetch fails.
        }
      }
    },
    [trees, onSelectPerson]
  );

  const treeColor = useMemo(() => (treeType === "administrative" ? "#2563eb" : "#c2410c"), [treeType]);

  return (
    <div className="graph-view" style={{ borderTop: `4px solid ${treeColor}` }}>
      {loading && <div className="graph-view__status">Loading hierarchy...</div>}
      {error && <div className="graph-view__status graph-view__status--error">{error}</div>}
      {!loading && !error && trees.length === 0 && (
        <div className="graph-view__status">No {treeType} hierarchy data available yet.</div>
      )}
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onNodeClick={handleNodeClick}
        nodeTypes={nodeTypes}
        fitView
        minZoom={0.1}
        maxZoom={2}
      >
        <Background />
        <Controls />
        <MiniMap pannable zoomable />
      </ReactFlow>
    </div>
  );
}
