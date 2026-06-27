export interface KnowledgeBase {
  id: string;
  name: string;
  description: string;
  documentCount: number;
  lastUpdated: string;
  icon: string;
}

export interface Conversation {
  id: string;
  title: string;
  preview: string;
  timestamp: string;
  messageCount: number;
  knowledgeBaseId: string;
}

export interface Source {
  id: string;
  title: string;
  content: string;
  documentName: string;
  pageNumber?: number;
  relevanceScore: number;
  highlightedText: string;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  sources?: Source[];
}
