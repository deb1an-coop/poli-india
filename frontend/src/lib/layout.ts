import type { Node, Edge } from "@xyflow/react";
import type { SubtreeNode } from "../api/types";

const H_SPACING = 260;
const V_SPACING = 150;
const FOREST_GAP = 1; // extra leaf-slots between separate root trees

interface LaidOutNode extends SubtreeNode {
  x: number;
  y: number;
}

/** Simple tidy-tree layout: leaves are placed left-to-right in traversal
 * order, internal nodes are centered above their children. Adequate for the
 * shallow (<=6 level) trees this tool renders; a very wide tree (hundreds
 * of siblings) would want a proper Reingold-Tilford implementation instead.
 *
 * Accepts a *forest* (multiple root nodes) rather than a single root,
 * because the political tree is not one connected tree -- the Prime
 * Minister, each state's Chief Minister, mayors, and panchayat heads are
 * all independent roots (see Post.reports_to_post_id being null for all of
 * them). Laying them out side by side avoids inventing a fake unifying
 * root node that would misrepresent India's federal structure.
 */
export function layoutForest(roots: SubtreeNode[]): { nodes: Node[]; edges: Edge[] } {
  let leafIndex = 0;
  const laidOut: LaidOutNode[] = [];

  function assign(node: SubtreeNode, depth: number): LaidOutNode {
    const y = depth * V_SPACING;
    let x: number;
    if (node.children.length === 0) {
      x = leafIndex * H_SPACING;
      leafIndex += 1;
    } else {
      const childNodes = node.children.map((child) => assign(child, depth + 1));
      const first = childNodes[0];
      const last = childNodes[childNodes.length - 1];
      x = (first.x + last.x) / 2;
    }
    const laid: LaidOutNode = { ...node, x, y };
    laidOut.push(laid);
    return laid;
  }

  for (const root of roots) {
    assign(root, 0);
    leafIndex += FOREST_GAP;
  }

  const nodes: Node[] = laidOut.map((n) => ({
    id: String(n.post_id),
    type: "postNode",
    position: { x: n.x, y: n.y },
    data: {
      title: n.title,
      treeType: n.tree_type,
      cadre: n.cadre,
      currentPersonId: n.current_person_id,
      currentPersonName: n.current_person_name,
      hasMoreChildren: n.has_more_children,
    },
  }));

  const edges: Edge[] = [];
  function collectEdges(node: SubtreeNode) {
    for (const child of node.children) {
      edges.push({
        id: `${node.post_id}-${child.post_id}`,
        source: String(node.post_id),
        target: String(child.post_id),
        label: child.edge_label ?? undefined,
        animated: false,
        style: { stroke: node.tree_type === "administrative" ? "#2563eb" : "#c2410c" },
      });
      collectEdges(child);
    }
  }
  for (const root of roots) collectEdges(root);

  return { nodes, edges };
}

export function layoutTree(root: SubtreeNode): { nodes: Node[]; edges: Edge[] } {
  return layoutForest([root]);
}
