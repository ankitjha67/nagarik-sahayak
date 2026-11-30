import { useState, useEffect, useRef, useCallback } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { AppHeader } from "../components/AppHeader";
import { BottomNav } from "../components/BottomNav";
import { Sidebar } from "../components/Sidebar";
import { ChatBubble, TypingIndicator, ToolProgressIndicator } from "../components/ChatBubble";
import { SchemeSelector } from "../components/SchemeSelector";
import { SmartProfiler } from "../components/SmartProfiler";
import { sendMessage, getChatHistory, transcribeAudio, uploadPdf, resetChat } from "../lib/api";
import {
  startRecording as startMicRecording, recogniseOnDevice, browserSpeechSupported,
  recordingSupported, extensionFor, getSttMode, getSttProvider,
} from "../lib/stt";
import { toast } from "sonner";
import { useLanguage } from "../lib/i18n";
import { SendHorizontal, Mic, MicOff, Loader2, Paperclip } from "lucide-react";

const RECORD_DURATION = 5; // seconds

export default function ChatPage({ userId, language = "hi" }) {
  const { tx } = useLanguage();
  const location = useLocation();
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [recordCountdown, setRecordCountdown] = useState(0);
  const [initialLoad, setInitialLoad] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sttLang, setSttLang] = useState(() => localStorage.getItem("ns_stt_lang") || "hi");
  const [v2Mode, setV2Mode] = useState("idle"); // idle | selecting | profiling | complete
  const [selectedSchemes, setSelectedSchemes] = useState([]);
  const messagesEndRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const countdownRef = useRef(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (userId) {
      getChatHistory(userId)
        .then((r) => {
          // Be strict: only an array is a message list. A non-array body (an
          // error object, or a stringified payload from an interceptor) used to
          // flow into state and later blow up `messages.map` with "a.map is not
          // a function", taking the whole chat screen down with an error
          // boundary. Coerce here so the chat always renders.
          const history = Array.isArray(r.data) ? r.data : [];
          setMessages(history);
          // A reload must show the existing conversation. Messages only render
          // in a non-idle mode, so restore "chat" when history isn't empty -
          // otherwise the thread loads into state but nothing is drawn.
          if (history.length > 0) setV2Mode("chat");
          setInitialLoad(false);
        })
        .catch(() => setInitialLoad(false));
    }
  }, [userId]);

  // Handle prefill from HomePage
  useEffect(() => {
    if (location.state?.prefill && !initialLoad) {
      setInput(location.state.prefill);
    }
    if (location.state?.startVoice && !initialLoad) {
      startRecording();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialLoad, location.state]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  // Cleanup timers on unmount
  useEffect(() => {
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
      if (countdownRef.current) clearInterval(countdownRef.current);
    };
  }, []);

  const handleSend = async () => {
    const text = input.trim();
    if (!text || loading) return;
    setInput("");
    setLoading(true);
    // Free-text chat must leave "idle", or the message list never renders
    // (messages are only drawn in chat/profiling/complete modes).
    if (v2Mode === "idle") setV2Mode("chat");

    // Show user message immediately with "sent" status
    const tempUserMsg = {
      id: `temp-${Date.now()}`, user_id: userId, role: "user",
      content: text, status: "sent",
      created_at: new Date().toISOString(), tool_calls: [],
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const res = await sendMessage(userId, text, language);
      const { user_message, bot_message } = res.data;

      // When the chat has just worked out eligibility, do NOT hand over the
      // forms yet. They would be filled from only the four chat answers and
      // leave most of each official form blank. Instead collect every detail
      // the eligible forms ask for - saving each to the profile so a later form
      // never asks twice - and generate the forms once the profile is complete.
      // This is the same SmartProfiler collection the scheme-picker uses.
      const eligible = (bot_message?.eligibility_results || [])
        .filter((r) => r.eligible)
        .map((r) => r.scheme);
      if (bot_message?.type === "profiler_complete" && eligible.length > 0) {
        // Show the eligibility summary, but strip the half-filled forms the
        // backend pre-generated so the citizen only ever downloads the complete
        // ones produced after their details are collected.
        const summary = { ...bot_message, pdf_urls: [], pdf_url: "" };
        setMessages((prev) => [
          ...prev.filter((m) => m && m.id !== tempUserMsg.id),
          user_message,
          summary,
        ].filter(Boolean));
        setSelectedSchemes(eligible);
        setV2Mode("profiling");
        return;
      }

      // Replace temp msg with real one (status=read) and add bot reply
      setMessages((prev) => [...prev.filter((m) => m && m.id !== tempUserMsg.id), user_message, bot_message].filter(Boolean));
    } catch {
      // Mark temp as failed
      setMessages((prev) => prev.map((m) => (m && m.id === tempUserMsg.id) ? { ...m, status: "sent" } : m));
      toast.error("Message failed to send");
    } finally {
      setLoading(false);
    }
  };

  const startRecording = useCallback(async () => {
    if (isRecording || loading) return;

    // On-device recognition (Web Speech API): the words leave the phone, the
    // audio never does. Chosen in settings; used only where the browser has it.
    if (getSttMode() === "browser" && browserSpeechSupported()) {
      setIsRecording(true);
      setRecordCountdown(RECORD_DURATION);
      try {
        const text = await recogniseOnDevice(sttLang, { maxSeconds: RECORD_DURATION });
        await processTranscription(null, text);
      } catch (err) {
        const code = err?.code || "";
        toast.error(code === "not-allowed" ? tx("chat.micDenied") : "Transcription failed", { duration: 5000 });
      } finally {
        setIsRecording(false);
        setRecordCountdown(0);
      }
      return;
    }

    if (!recordingSupported()) {
      toast.error(tx("chat.micDenied"), { duration: 5000 });
      return;
    }
    try {
      // Whatever container this browser can produce (WebM on Chrome/Android,
      // MP4 on iPhone Safari, OGG on Firefox); the server accepts them all.
      const rec = await startMicRecording();
      mediaRecorderRef.current = {
        state: "recording",
        stop: async () => {
          mediaRecorderRef.current.state = "inactive";
          const { blob, mime } = await rec.stop();
          if (countdownRef.current) clearInterval(countdownRef.current);
          setRecordCountdown(0);
          setIsRecording(false);
          if (blob.size > 0) await processTranscription(blob, "", mime);
        },
      };
      setIsRecording(true);
      setRecordCountdown(RECORD_DURATION);
      toast.info(`${RECORD_DURATION}${tx("chat.recordingStarted")}`);

      // Countdown ticker
      let remaining = RECORD_DURATION;
      countdownRef.current = setInterval(() => {
        remaining -= 1;
        setRecordCountdown(remaining);
        if (remaining <= 0) {
          clearInterval(countdownRef.current);
        }
      }, 1000);

      // Auto-stop after 5 seconds
      timerRef.current = setTimeout(() => {
        if (mediaRecorderRef.current && mediaRecorderRef.current.state === "recording") {
          mediaRecorderRef.current.stop();
        }
      }, RECORD_DURATION * 1000);
    } catch (err) {
      toast.error(tx("chat.micDenied"), { duration: 5000 });
    }
  }, [isRecording, loading]);

  const stopRecording = () => {
    if (timerRef.current) clearTimeout(timerRef.current);
    if (countdownRef.current) clearInterval(countdownRef.current);
    if (mediaRecorderRef.current && mediaRecorderRef.current.state === "recording") {
      mediaRecorderRef.current.stop();
    }
  };

  // Either a recorded blob (any container) or text the browser recognised.
  const processTranscription = async (blob, text = "", mime = "") => {
    setLoading(true);
    try {
      const formData = new FormData();
      if (blob) formData.append("audio", blob, `recording.${extensionFor(mime || blob.type)}`);
      if (text) formData.append("text", text);
      formData.append("user_id", userId);
      formData.append("language", sttLang);
      const provider = text ? "client" : getSttProvider();
      if (provider) formData.append("provider", provider);

      const res = await transcribeAudio(formData);
      if (res.data.success) {
        const { user_message, bot_message } = res.data;

        // Voice must reroute into the scheme collection exactly like typing does
        // (see handleSend). Without this, speaking "apply for Atal Pension
        // Yojana" showed the confirmation but stayed in chat, so the next spoken
        // answer went to the generic intake instead of the form collection.
        const eligible = (bot_message?.eligibility_results || [])
          .filter((r) => r.eligible)
          .map((r) => r.scheme);
        if (bot_message?.type === "profiler_complete" && eligible.length > 0) {
          const summary = { ...bot_message, pdf_urls: [], pdf_url: "" };
          setMessages((prev) => [...prev, user_message, summary].filter(Boolean));
          setSelectedSchemes(eligible);
          setV2Mode("profiling");
        } else {
          setMessages((prev) => [...prev, user_message, bot_message]);
        }

        if (res.data.is_mock) {
          toast.info("Demo mode - mock transcript used");
        } else {
          toast.success(`${res.data.provider || "speech"} · ${sttLang === "hi" ? "हिंदी" : "English"}`);
        }
      } else {
        toast.error(res.data.error || "Transcription failed");
      }
    } catch (err) {
      const detail = err?.response?.data?.detail || "Transcription failed";
      toast.error(detail);
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      toast.error("Only PDF files are accepted");
      return;
    }
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("user_id", userId);
      const res = await uploadPdf(formData);
      if (res.data.success) {
        const confirmMsg = {
          id: `upload-${Date.now()}`, user_id: userId, role: "assistant",
          content: `PDF uploaded successfully: ${res.data.filename}\nYou can now ask me questions about this document.`,
          status: "delivered", created_at: new Date().toISOString(), tool_calls: [],
        };
        setMessages((prev) => [...prev, confirmMsg]);
        toast.success("PDF uploaded successfully");
      }
    } catch {
      toast.error("PDF upload failed");
    } finally {
      setLoading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleNewChat = async () => {
    try {
      await resetChat(userId);
      setMessages([]);
      setInput("");
      setV2Mode("idle");
      setSelectedSchemes([]);
      toast.success(tx("chat.newChatStarted"));
    } catch {
      toast.error("Chat reset failed");
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div data-testid="chat-page" className="min-h-screen bg-gray-50 flex flex-col">
      <AppHeader onMenuClick={() => setSidebarOpen(true)} onNewChat={handleNewChat} />
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-4 py-4 max-w-md mx-auto w-full pb-36">
        {/* V2 Flow: Scheme Selection (shown when no messages and idle) */}
        {messages.length === 0 && !initialLoad && v2Mode === "idle" && (
          <div className="animate-fade-in-up">
            <div className="text-center py-4 mb-2">
              <img
                src="/logo.png"
                alt="Nagarik Sahayak"
                className="w-14 h-14 mx-auto mb-2 rounded-xl"
                onError={(e) => { e.target.style.display = "none"; }}
              />
              <h3 className="text-base font-bold text-[#000080] font-['Mukta']">
                {tx("chat.welcome")}
              </h3>
              <p className="text-xs text-gray-400 font-['Nunito'] mt-1">
                {tx("chat.welcomeSub")}
              </p>
            </div>
            <SchemeSelector
              userId={userId}
              onSchemesSelected={(schemes) => {
                setSelectedSchemes(schemes);
                setV2Mode("profiling");
                // Add system message
                setMessages((prev) => [
                  ...prev,
                  {
                    id: `sys-${Date.now()}`,
                    role: "assistant",
                    content: `${tx("chat.selectedSchemes").replace("{n}", schemes.length)}\n${schemes.map((s, i) => `${i + 1}. ${s}`).join("\n")}\n\n${tx("chat.nowCompleteProfile")}`,
                    created_at: new Date().toISOString(),
                  },
                ]);
              }}
            />
            {/* Legacy chat option */}
            <div className="text-center mt-4 pt-3 border-t border-gray-100">
              <p className="text-[10px] text-gray-400 font-['Nunito'] mb-1">{tx("chat.orStartTalking")}</p>
              <button
                data-testid="start-chat-btn"
                onClick={async () => {
                  setV2Mode("chat");
                  setLoading(true);
                  try {
                    const res = await sendMessage(userId, "namaste", language);
                    setMessages([res.data.user_message, res.data.bot_message]);
                  } catch {}
                  setLoading(false);
                }}
                className="text-xs text-[#000080] font-bold font-['Mukta'] hover:underline"
              >
                {tx("chat.startConversation")}
              </button>
            </div>
          </div>
        )}

        {/* V2 Smart Profiler */}
        {v2Mode === "profiling" && (
          <div className="mb-4">
            <div className="space-y-3 stagger-children">
              {(Array.isArray(messages) ? messages : []).filter(Boolean).map((msg) => (
                <ChatBubble key={msg.id} message={msg} />
              ))}
            </div>
            <div className="mt-3">
              <SmartProfiler
                userId={userId}
                schemeNames={selectedSchemes}
                onMessage={(msg) => setMessages((prev) => [...prev, { ...msg, id: `p-${Date.now()}-${Math.random()}` }])}
                onComplete={(data) => {
                  setV2Mode("complete");
                  const refused = data.refused || [];
                  const flagged = data.flagged_for_review || [];
                  // Report what actually happened. Announcing "N forms ready"
                  // while quietly dropping refused schemes leaves someone
                  // wondering what became of a scheme they chose - and reads
                  // absurdly ("0 forms ready!") when everything was refused.
                  let content;
                  if (data.count === 0) {
                    content = tx("chat.noFormPrepared");
                  } else {
                    content = tx("chat.formsReadyCount").replace("{n}", data.count);
                    if (refused.length) {
                      content += `\n${tx("chat.formRefusedCount").replace("{n}", refused.length)}`;
                    }
                    if (flagged.length) {
                      content += `\n${tx("chat.flaggedCount").replace("{n}", flagged.length)}`;
                    }
                  }
                  setMessages((prev) => [
                    ...prev,
                    {
                      id: `done-${Date.now()}`,
                      role: "assistant",
                      content,
                      created_at: new Date().toISOString(),
                      pdf_urls: data.pdf_urls,
                      refused,
                      flagged_for_review: flagged,
                      user_id: userId,
                    },
                  ]);
                }}
              />
            </div>
          </div>
        )}

        {/* Regular chat messages (legacy or v2 complete) */}
        {(v2Mode === "chat" || v2Mode === "complete") && (
          <div className="space-y-3 stagger-children">
            {(Array.isArray(messages) ? messages : []).filter(Boolean).map((msg) => (
              <ChatBubble key={msg.id} message={msg} />
            ))}
          </div>
        )}

        {loading && <ToolProgressIndicator />}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Bar - hidden during per-scheme collection so the citizen answers
          in the SmartProfiler (which validates each field and saves it to the
          profile). Otherwise voice/text here would hit the generic chat intake
          instead, re-running eligibility across every scheme. */}
      {v2Mode !== "profiling" && (
      <div className="fixed bottom-14 left-0 right-0 bg-white border-t border-gray-100 px-3 py-2.5 z-30">
        <div className="max-w-md mx-auto flex items-center gap-2">
          {/* Hidden file input */}
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf"
            className="hidden"
            onChange={handleFileUpload}
            data-testid="pdf-file-input"
          />

          {/* Paperclip Button */}
          <button
            data-testid="chat-attach-btn"
            onClick={() => fileInputRef.current?.click()}
            disabled={loading || isRecording}
            title={tx("chat.uploadPdf")}
            aria-label="Upload PDF file"
            className="w-10 h-10 rounded-full flex items-center justify-center transition-all flex-shrink-0 bg-gray-100 text-gray-500 hover:bg-[#FFF0E0] hover:text-[#FF9933]"
          >
            <Paperclip size={18} />
          </button>

          {/* Language Toggle for STT */}
          <button
            data-testid="stt-lang-toggle"
            onClick={() => {
              const next = sttLang === "hi" ? "en" : "hi";
              setSttLang(next);
              localStorage.setItem("ns_stt_lang", next);
              toast.info(next === "hi" ? "Voice: हिंदी" : "Voice: English", { duration: 1500 });
            }}
            disabled={loading || isRecording}
            title={sttLang === "hi" ? "Voice language: Hindi - click to switch" : "Voice language: English - click to switch"}
            aria-label={sttLang === "hi" ? "Switch voice language to English" : "Switch voice language to Hindi"}
            className="w-10 h-10 rounded-full flex items-center justify-center transition-all flex-shrink-0 bg-[#E6E6F2] text-[#000080] hover:bg-[#D0D0E8] active:scale-95 text-xs font-bold font-['Mukta']"
          >
            {sttLang === "hi" ? "हि" : "EN"}
          </button>

          {/* Mic Button with countdown */}
          <button
            data-testid="chat-mic-btn"
            onClick={isRecording ? stopRecording : startRecording}
            disabled={loading && !isRecording}
            title={isRecording ? tx("chat.stopRecording") : tx("home.askByVoice")}
            aria-label={isRecording ? "Stop recording" : "Start voice recording"}
            className={`relative w-10 h-10 rounded-full flex items-center justify-center transition-all flex-shrink-0 ${
              isRecording
                ? "bg-red-500 text-white recording-pulse"
                : "bg-[#FFF0E0] text-[#FF9933] hover:bg-[#FFE0C0] active:scale-95"
            }`}
          >
            {isRecording ? <MicOff size={18} /> : <Mic size={18} />}
            {isRecording && recordCountdown > 0 && (
              <span
                data-testid="mic-countdown"
                className="absolute -top-1 -right-1 w-5 h-5 rounded-full bg-white border-2 border-red-500 text-[10px] font-bold text-red-500 flex items-center justify-center"
              >
                {recordCountdown}
              </span>
            )}
          </button>

          {/* Text Input */}
          <input
            data-testid="chat-input"
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={tx("chat.inputPlaceholder")}
            disabled={loading || isRecording}
            className="flex-1 h-10 rounded-full bg-gray-50 border border-gray-200 px-4 text-sm font-['Nunito'] placeholder:text-gray-400 focus:outline-none focus:ring-2 focus:ring-[#FF9933] focus:border-transparent transition-all"
          />

          {/* Send Button */}
          <button
            data-testid="chat-send-btn"
            onClick={handleSend}
            disabled={!input.trim() || loading}
            className={`w-10 h-10 rounded-full flex items-center justify-center transition-all flex-shrink-0 ${
              input.trim()
                ? "bg-[#FF9933] text-white shadow-md hover:bg-[#E68A00] hover:scale-105"
                : "bg-gray-100 text-gray-400"
            }`}
          >
            {loading ? (
              <Loader2 size={18} className="animate-spin" />
            ) : (
              <SendHorizontal size={18} />
            )}
          </button>
        </div>
      </div>
      )}

      <BottomNav />
    </div>
  );
}
