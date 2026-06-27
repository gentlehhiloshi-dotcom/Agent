import { Source } from "@/components/rag-dashboard/types";

export interface PreviewConversation {
  id: string;
  title: string;
  preview: string;
  timestamp: string;
}

export const knowledgeBases = [
  { id: "kb-product", name: "产品技术文档", iconSeed: "kb-product" },
  { id: "kb-service", name: "客户服务手册", iconSeed: "kb-service" },
  { id: "kb-train", name: "内部培训资料", iconSeed: "kb-train" },
  { id: "kb-law", name: "法规合规文档", iconSeed: "kb-law" },
];

export const previewConversations: PreviewConversation[] = [
  {
    id: "c1",
    title: "产品功能咨询",
    preview: "关于核心模块的使用方式...",
    timestamp: "10 分钟前",
  },
  {
    id: "c2",
    title: "技术文档查询",
    preview: "API 接口调用示例...",
    timestamp: "1 小时前",
  },
  {
    id: "c3",
    title: "部署流程说明",
    preview: "JWT Token 认证方式...",
    timestamp: "昨天",
  },
];

export const previewSources: Source[] = [
  {
    id: "s1",
    title: "API 认证指南",
    content:
      "OAuth 2.0 授权码流程是最安全的授权方式，适用于服务端应用。",
    documentName: "authentication-guide.pdf",
    relevanceScore: 0.95,
    highlightedText: "OAuth 2.0 授权码流程是最安全的授权方式...",
  },
  {
    id: "s2",
    title: "安全最佳实践",
    content: "令牌应该使用加密存储，并设置合理的过期时间。",
    documentName: "security-best-practices.pdf",
    relevanceScore: 0.88,
    highlightedText: "令牌应该使用加密存储...",
  },
  {
    id: "s3",
    title: "开发者快速入门",
    content: "在开发者控制台中注册您的应用后，即可获得 API 访问凭证。",
    documentName: "quick-start-guide.pdf",
    relevanceScore: 0.82,
    highlightedText: "注册应用后即可获得 API 访问凭证...",
  },
  {
    id: "s4",
    title: "部署运维手册",
    content: "生产环境建议使用 JWT Token 进行服务间认证。",
    documentName: "deploy-guide.pdf",
    relevanceScore: 0.79,
    highlightedText: "生产环境建议使用 JWT Token...",
  },
];

export const initialAssistantReply = `根据知识库文档，系统支持以下认证方式：

1. JWT Token 认证
适用于服务间通信，Token 有效期为 24 小时。

2. API Key 认证
适用于第三方集成，需在控制台申请。

3. OAuth 2.0
适用于用户授权场景，支持授权码模式。`;
