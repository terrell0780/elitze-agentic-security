import express from 'express';
import { createServer as createViteServer } from 'vite';
import { GoogleGenAI } from '@google/genai';
import dotenv from 'dotenv';

dotenv.config();

const app = express();
app.use(express.json());

const apiKey = process.env.GEMINI_API_KEY || '';
const ai = new GoogleGenAI({ apiKey });

app.post('/api/analyze', async (req, res) => {
  try {
    const { codeSnippet, language, vulnerabilityType } = req.body;
    const prompt = `You are an expert security engineer and code auditor specializing in RCE, command injection, and agentic framework safety. Analyze this ${language || 'Python'} code snippet regarding vulnerability "${vulnerabilityType || 'Security Audit'}":\n\n\`\`\`${language || 'python'}\n${codeSnippet}\n\`\`\`\n\nProvide a JSON response with: \n1. "vulnerabilityFound": boolean\n2. "severity": "Critical" | "High" | "Medium" | "Low"\n3. "cvss": number\n4. "explanation": string\n5. "secureCode": string (fully fixed code snippet)\n6. "diffExplanation": string`;
    
    const response = await ai.models.generateContent({
      model: 'gemini-2.5-flash',
      contents: prompt,
      config: {
        responseMimeType: 'application/json'
      }
    });
    
    const data = JSON.parse(response.text || '{}');
    res.json(data);
  } catch (error: any) {
    console.error('Analysis error:', error);
    res.status(500).json({ error: error.message || 'Analysis failed' });
  }
});

app.post('/api/static-scan', async (req, res) => {
  try {
    const { sourceCode } = req.body;
    const prompt = `Perform a rigorous static security scan on this codebase snippet. Look for dangerous sinks (e.g. eval, exec, subprocess with shell=True), unsafe deserialization (pickle), hardcoded secrets/API keys, SQL injection risks, and broken authentication checks. Return a JSON array of findings with fields: "id", "sinkName", "riskLevel", "cwe", "description", "lineHint", "remediation".\n\n\`\`\`python\n${sourceCode}\n\`\`\``;

    const response = await ai.models.generateContent({
      model: 'gemini-2.5-flash',
      contents: prompt,
      config: {
        responseMimeType: 'application/json'
      }
    });

    const data = JSON.parse(response.text || '[]');
    res.json(data);
  } catch (error: any) {
    console.error('Static scan error:', error);
    res.status(500).json({ error: error.message || 'Static scan failed' });
  }
});

app.post('/api/rag-query', async (req, res) => {
  try {
    const { query, documents } = req.body;
    const context = Array.isArray(documents) ? documents.map((d: any) => `[Doc: ${d.title}]\n${d.content}`).join('\n\n') : '';
    
    const prompt = `You are a RAG (Retrieval-Augmented Generation) security assistant for Elitze Security Studio. Answer the user query strictly based on the provided retrieved knowledge base documents. If the answer is not in the documents, state so.\n\nRetrieved Knowledge Base:\n${context}\n\nUser Query: ${query}`;

    const response = await ai.models.generateContent({
      model: 'gemini-2.5-flash',
      contents: prompt,
    });

    res.json({ answer: response.text || 'No answer generated.' });
  } catch (error: any) {
    console.error('RAG query error:', error);
    res.status(500).json({ error: error.message || 'RAG query failed' });
  }
});

app.post('/api/chat', async (req, res) => {
  try {
    const { messages } = req.body;
    const chat = ai.chats.create({
      model: 'gemini-2.5-flash',
      config: {
        systemInstruction: 'You are Elitze Security AI, an elite autonomous code security auditor and expert in preventing Remote Code Execution (RCE), prompt injection, and agentic framework vulnerabilities. Provide concise, expert remediation advice and secure code diffs.'
      }
    });
    
    const lastMsg = messages[messages.length - 1].content;
    const response = await chat.sendMessage({ message: lastMsg });
    res.json({ reply: response.text });
  } catch (error: any) {
    console.error('Chat error:', error);
    res.status(500).json({ error: error.message || 'Chat failed' });
  }
});

async function startServer() {
  const vite = await createViteServer({
    server: { middlewareMode: true },
    appType: 'spa'
  });
  
  app.use(vite.middlewares);
  
  const PORT = 3000;
  app.listen(PORT, '0.0.0.0', () => {
    console.log(`Server running on http://localhost:${PORT}`);
  });
}

startServer();
