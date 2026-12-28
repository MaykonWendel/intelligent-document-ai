# Intelligent Document AI

Plataforma inteligente para upload de documentos (PDF, DOCX e TXT) e perguntas sobre seus conteúdos, com respostas fundamentadas em fontes verificáveis usando arquitetura RAG.

## Tecnologias

- **Linguagens:** Python, TypeScript, SQL
- **Backend:** FastAPI, LangChain, PostgreSQL + pgvector, Redis
- **Frontend:** React, Vite, TypeScript
- **Infraestrutura:** Docker, Docker Compose
- **LLMs:** Google Gemini (principal) + suporte multi-LLM para comparação

## Funcionalidades planejadas

- [ ] Upload e processamento de PDF, DOCX e TXT
- [ ] Extração, segmentação (chunking) e geração de embeddings
- [ ] Busca semântica e híbrida (vetorial + full-text)
- [ ] Arquitetura RAG com citações verificáveis
- [ ] Avaliação de alucinações
- [ ] Monitoramento de custos e latência
- [ ] Autenticação JWT e isolamento de documentos por usuário
- [ ] Comparação entre diferentes LLMs

## Fluxo de desenvolvimento

Este projeto segue fluxo baseado em Issues, branches dedicadas, Pull Requests e Code Review.