import { useEffect, useState } from 'react';
import toast from 'react-hot-toast';
import AppLayout from '../components/AppLayout';
import ChatbotInterface from '../components/ChatbotInterface';
import ChatHistory from '../components/ChatHistory';
import { aiService } from '../services/domainServices';
import { useLanguage } from '../context/LanguageContext';

export default function AssistantPage() {
  const { language } = useLanguage();
  const [conversations, setConversations] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      text: 'Namaste! I am JANSAARTHI AI. Ask me about Indian government schemes, required documents, or your uploaded certificates in English, Hindi, or Telugu.',
      timestamp: 'Now',
      citations: [],
    },
  ]);
  const [sending, setSending] = useState(false);

  const loadSessionMessages = async (sessionId, fallbackMessages = null) => {
    if (Array.isArray(fallbackMessages) && fallbackMessages.length) {
      setMessages(fallbackMessages);
      return;
    }
    try {
      const detail = await aiService.getHistory(sessionId);
      setMessages(Array.isArray(detail.messages) ? detail.messages : []);
    } catch {
      setMessages([]);
    }
  };

  useEffect(() => {
    aiService
      .getHistory()
      .then((res) => {
        const list = res.conversations || res.sessions || [];
        if (list.length) {
          setConversations(list);
          setActiveConvId(list[0].id);
          loadSessionMessages(list[0].id, list[0].messages);
        }
      })
      .catch(() => {});
  }, []);

  const handleSelectConversation = (conv) => {
    setActiveConvId(conv.id);
    loadSessionMessages(conv.id, conv.messages);
  };

  const handleNewChat = () => {
    setActiveConvId(null);
    setMessages([
      {
        id: 'welcome-new',
        role: 'assistant',
        text: 'Started a new session. How can I help you with your government documents or scheme applications today?',
        timestamp: 'Now',
        citations: [],
      },
    ]);
  };

  const handleSendMessage = async (text) => {
    const userMsg = {
      id: `u-${Date.now()}`,
      role: 'user',
      text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    setMessages((prev) => [...prev, userMsg]);
    setSending(true);
    try {
      const res = await aiService.sendMessage({
        message: text,
        language,
        session_id: activeConvId || undefined,
      });
      if (res.session_id && !activeConvId) {
        setActiveConvId(res.session_id);
        setConversations((prev) => [
          {
            id: res.session_id,
            title: text.slice(0, 60),
            updatedAt: new Date().toISOString(),
            lastMessage: (res.reply || '').slice(0, 120),
          },
          ...prev.filter((c) => c.id !== res.session_id),
        ]);
      }
      const botMsg = {
        id: res.assistant_message_id || `a-${Date.now()}`,
        role: 'assistant',
        text: res.reply || res.answer || 'No grounded response returned.',
        citations: res.citations || [],
        suggestions: res.suggestions || [],
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err) {
      toast.error(err.message || 'AI Assistant unavailable');
    } finally {
      setSending(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#176B52]">
            Multilingual Copilot
          </p>
          <h1 className="font-heading mt-1 text-3xl font-extrabold uppercase text-[#10243A] sm:text-4xl">
            AI Document &amp; Scheme Assistant
          </h1>
          <p className="text-sm text-[#1E293B]/80">
            Grounded answers with verified official portal citations in English, Hindi, and Telugu.
          </p>
        </div>

        <div className="grid gap-6 lg:grid-cols-12">
          <div className="lg:col-span-4">
            <ChatHistory
              conversations={conversations}
              activeId={activeConvId}
              onSelect={handleSelectConversation}
              onNewChat={handleNewChat}
            />
          </div>
          <div className="lg:col-span-8">
            <ChatbotInterface
              messages={messages}
              onSendMessage={handleSendMessage}
              sending={sending}
            />
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
