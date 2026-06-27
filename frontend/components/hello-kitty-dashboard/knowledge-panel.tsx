"use client";

import { useCallback, useEffect, useState } from "react";
import { Database, RefreshCw, Trash2 } from "lucide-react";
import { toast } from "sonner";
import {
  ApiError,
  deleteKnowledgeDocument,
  getKnowledgeStats,
  KnowledgeStatsDto,
} from "@/lib/api";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { KittyGridIcon } from "./kitty-icon";

interface KnowledgePanelProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  canManage: boolean;
}

export function KnowledgePanel({
  open,
  onOpenChange,
  canManage,
}: KnowledgePanelProps) {
  const [stats, setStats] = useState<KnowledgeStatsDto | null>(null);
  const [loading, setLoading] = useState(false);
  const [pendingDelete, setPendingDelete] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadStats = useCallback(async () => {
    setLoading(true);
    try {
      const data = await getKnowledgeStats();
      setStats(data);
    } catch (error) {
      const detail =
        error instanceof ApiError
          ? error.message
          : error instanceof Error
            ? error.message
            : "加载失败";
      toast.error("无法加载向量库", { description: detail });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (open) {
      loadStats();
    }
  }, [open, loadStats]);

  const handleDelete = async () => {
    if (!pendingDelete) return;
    setDeleting(true);
    try {
      const result = await deleteKnowledgeDocument(pendingDelete);
      toast.success(`已删除「${result.filename}」`, {
        description: `移除 ${result.deleted_chunks} 条向量，库内剩余 ${result.remaining_vectors} 条`,
      });
      setPendingDelete(null);
      await loadStats();
    } catch (error) {
      const detail =
        error instanceof ApiError
          ? error.message
          : error instanceof Error
            ? error.message
            : "删除失败";
      toast.error("删除失败", { description: detail });
    } finally {
      setDeleting(false);
    }
  };

  return (
    <>
      <Dialog open={open} onOpenChange={onOpenChange}>
        <DialogContent className="flex max-h-[85vh] flex-col sm:max-w-2xl">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Database className="h-5 w-5" style={{ color: "var(--hk-primary)" }} />
              向量库总览
            </DialogTitle>
            <DialogDescription>
              查看已入库文档与向量块数量
              {canManage ? "，管理员/编辑者可删除指定文档的向量。" : "。"}
            </DialogDescription>
          </DialogHeader>

          <div className="flex items-center justify-between gap-2 py-1">
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <Badge variant="outline">
                向量总数 {stats?.vector_count ?? "—"}
              </Badge>
              <Badge variant="outline">
                可检索 {stats?.searchable_count ?? "—"}
              </Badge>
              {stats && (
                <Badge
                  className="text-white"
                  style={{
                    background: stats.index_healthy
                      ? "var(--hk-primary)"
                      : "#f97316",
                  }}
                >
                  {stats.index_healthy ? "索引正常" : "索引滞后"}
                </Badge>
              )}
            </div>
            <Button
              variant="outline"
              size="sm"
              className="gap-1"
              onClick={loadStats}
              disabled={loading}
            >
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              刷新
            </Button>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto rounded-xl border">
            {!stats?.files.length ? (
              <div className="p-8 text-center text-sm text-muted-foreground">
                {loading ? "加载中…" : "暂无入库文档，请先上传文件。"}
              </div>
            ) : (
              <table className="w-full text-sm">
                <thead className="sticky top-0 bg-muted/80 backdrop-blur">
                  <tr className="border-b text-left text-xs text-muted-foreground">
                    <th className="px-4 py-3 font-medium">文档</th>
                    <th className="w-24 px-4 py-3 font-medium">向量块</th>
                    {canManage && (
                      <th className="w-24 px-4 py-3 text-right font-medium">操作</th>
                    )}
                  </tr>
                </thead>
                <tbody>
                  {stats.files.map((file, index) => (
                    <tr key={file.filename} className="border-b last:border-0">
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <KittyGridIcon
                            seed={`kb-file-${index}`}
                            className="h-7 w-7 shrink-0"
                          />
                          <span className="break-all font-medium">{file.filename}</span>
                        </div>
                      </td>
                      <td className="px-4 py-3">{file.chunk_count}</td>
                      {canManage && (
                        <td className="px-4 py-3 text-right">
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-8 gap-1 text-destructive hover:text-destructive"
                            onClick={() => setPendingDelete(file.filename)}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                            删除
                          </Button>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </DialogContent>
      </Dialog>

      <AlertDialog
        open={Boolean(pendingDelete)}
        onOpenChange={(next) => !next && setPendingDelete(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>确认删除向量？</AlertDialogTitle>
            <AlertDialogDescription>
              将从向量库中删除「{pendingDelete}」的全部 chunk。磁盘上的 uploads
              原文件不会删除，但 RAG 将无法再检索该文档内容。
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={deleting}>取消</AlertDialogCancel>
            <AlertDialogAction
              disabled={deleting}
              className="bg-destructive text-white hover:bg-destructive/90"
              onClick={(e) => {
                e.preventDefault();
                void handleDelete();
              }}
            >
              {deleting ? "删除中…" : "确认删除"}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  );
}
