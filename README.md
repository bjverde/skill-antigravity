# Antigravity Skills & Kit - Guia do Projeto

Este repositório contém as **Skills e Configurações** especializadas para o ecossistema Antigravity (IA), focadas principalmente no **Adianti Framework**, **FormDin v4** e **FormDin v5**.

Este projeto deve ser clonado dentro da pasta raiz do seu projeto Adianti/FormDin para que a IA (Antigravity ou Claude Code) reconheça as instruções facilitando o desenvolvimento. Em conjunto será utilizado o Antigravity Kit (Global), algumas skill do Awesome Skills (local) e GSD (Global).

# Instalação resumida
Abaixo um resumo de como instalar o Antigravity e as skills:

1. Tenha o Antigravity instalado
1. Clone o seu projeto Adianti/FormDin
1. Instale esse projeto skill-antigravity na pasta raiz do seu projeto Adianti/FormDin
1. Instalar o Antigravity Kit Globalmente
1. Instalar o Awesome Skills localmente, somentes as recomendadas ou que for pertinente para o seu projeto. ***🚫NÃO instale todas as skills do Awesome Skills, pois são milhares e vai deixar o Antigravity lento. 🐌***

# Instalação detalhada 


## 0. Seu projeto
1. Clone o seu projeto Adianti/FormDin
2. Abra o seu projeto no Antigravity
3. verifique que no .gitignore do seu projeto tem a linha .agent, se não tiver, adicione e commite a alteração
4. abra o terminal dentro do Antigravity e execute a próxima seção para instalar as skills


## 1. Instalação das Skills para Adianti/FormDin de forma local

Para garantir que a IA conheça as regras do Adianti/FormDin, as skills devem estar na pasta `.agent`.
* url: https://github.com/vudovn/antigravity-kit
* web App Example - Step-by-step guide to creating a web application
* Online Docs - Browse all documentation online

**Como Clonar Localmente:**
Acesse a pasta raiz do seu projeto e execute:
```bash
git clone https://github.com/bjverde/skill-antigravity.git .agent
```

---

## 2. Instalação do Antigravity Kit (Global)

O **Antigravity Kit** fornece agentes especialistas (Frontend, Backend, etc.) e workflows estruturados para a IA.

**Instalação Global (NPM):**
Esse processo de instalar exige que você tenha o Node.js instalado. Não gosto desse metodo pois te obriga ter no NodeJs só para baixo arquivos arquivo. Se não tem ou não quer instalar, pule para a instalação manual (recomendo).

```bash
npm install -g @vudovn/ag-kit
```

**Instalação Globa Sem Node.js (Recomendado):**
Foi criada a skill `ag-kit-installer` para instalar o Antigravity kit globalmente no windows usando o script Python. Se não tiver python instalado a skill vai executar os comandos via PowerShell.

1. Abra o toogle de agents do Antigravity
1. De comando "Instalar Antigravity Kit globalmente" ou forma alternativa execute o comando python abaixo no terminal dentro da pasta do projeto no Antigravity:
   ```bash
   python .agent/skills/ag-kit-installer/scripts/install_ag_kit.py
   ```
   *O script irá baixar o repositório oficial e organizar as pastas `agents/`, `skills/`, `workflows/` e `rules/` automaticamente na sua pasta global `%USERPROFILE%\.gemini\antigravity\`.*
1. Vericando se a instalação foi bem sucedida, feche o Antigravity e abra novamente. Abra o toogle de agents do Antigravity e chame @documentation-specialist e veja se ele responde. Se sim, a instalação foi bem sucedida.


## 3. Awesome Skills localmente

Instalar o Awesome Skills localmente, somentes as recomendadas ou que for pertinente para o seu projeto. ***🚫NÃO instale todas as skills do Awesome Skills, pois são milhares e vai deixar o Antigravity lento. 🐌***

**DESATIVADO POR ENQUANTO, estava duplicado com o Antigravity Kit**

# Dicas de Agentes, Skills, Rules e Workflows de projetos externos

## Antigravity Kit
O Antigravity Kit transforma a IA em uma "equipe virtual" através de agentes especialistas. Aqui estão alguns dos principais incluídos no kit:

🛠️ Engenharia e Desenvolvimento
* @backend-specialist: Focado em lógica de servidor, APIs e arquitetura de sistemas.
* @frontend-specialist: Especialista em UI/UX, CSS moderno, JavaScript e frameworks web.
* @debugger: Um agente focado exclusivamente em análise sistemática de logs e correção de erros.
* @database-architect: Especialista em modelagem de dados relacional e otimização de queries SQL.

🛡️ Qualidade e Segurança
* @security-auditor: Analisa o código em busca de vulnerabilidades como SQL Injection e falhas de autenticação.
* @test-engineer: Ajuda a criar planos de teste, testes unitários e automação de QA.

📋 Planejamento e Documentação
* @product-planner: Auxilia no brainstorming de funcionalidades e na criação de MVPs (utiliza o comando /brainstorm).
* @documentation-specialist: Ideal para manter o README atualizado ou criar novas skills (utiliza o comando /doc).

🚀 Outras Especialidades
* @devops-engineer: Focado em deploys, CI/CD e configurações de servidor (como o Wamp64/Apache).
* @seo-growth: Especialista em otimização para motores de busca e estratégias de crescimento.

### Como utilizá-los?
Você não precisa chamar um por um manualmente na maioria das vezes. Quando você inicia um workflow (como o /create ou /debug), o Antigravity automaticamente seleciona o "especialista" mais adequado para aquela tarefa.

Dica para seu projeto: Como você trabalha muito com PHP e Adianti, o @backend-specialist e o @database-architect serão seus parceiros mais frequentes!


## 1. Stack Adianti (PHP/Web/DB)
Utilize estas skills genéricas (do Awesome Skills) para complementar as do projeto:
- `@debugging-strategies` (Estratégias de depuração PHP)
- `@api-design-principles` (Design de APIs RestService)
- `sql-injection-testing` (Segurança em consultas SQL)
- `@security-auditor` (Auditoria de segurança de código)

---

# 🛠️ Ferramentas Especializadas do Projeto

Estas são as ferramentas desenvolvidas especificamente para o workflow da Adianti/FormDin. Elas estão localizadas na pasta `.agent/`.

## 🧠 Skills Locais (`.agent/skills/`)

As skills definem o "conhecimento especializado" da IA sobre o projeto.

| Nome | Descrição | Quando usar |
| :--- | :--- | :--- |
| [**adianti-codegen**](skills/adianti-codegen/SKILL.md) | Gerador de telas List e Form seguindo o padrão. | Ao precisar criar uma nova tela de cadastro ou consulta. |
| [**adianti-form-field-style**](skills/adianti-form-field-style/SKILL.md) | Padroniza o estilo de código na criação e configuração de campos (Padrão FormDin default vs Adianti sob demanda). | Ao declarar campos em formulários, filtros de listagem e telas migradas. |
| [**adianti-form**](skills/adianti-form/SKILL.md) | Guia completo de Formulários e Componentes de Entrada: `BootstrapFormBuilder` responsivo, seleções `TDB*`, máscaras, validações, interações dinâmicas, upload e mestre-detalhe. | Ao criar ou ajustar formulários, campos, máscaras, validações, uploads ou mestre-detalhe. |
| [**adianti-datagrid**](skills/adianti-datagrid/SKILL.md) | Guia completo de DataGrids e telas `List.php`: colunas ordenáveis, datas BR, filtros De/Até, ações, paginação, transformers, totais, exportação CSV/PDF e operações em lote. | Ao criar ou ajustar DataGrids, colunas, filtros de período, paginação ou ações em lote. |
| [**adianti-log**](skills/adianti-log/SKILL.md) | Guia completo de Auditoria e Logs no Adianti 8.7+ (`SystemChangeLogTrait`, `SystemSqlLogService`, `SystemRequestLogService`, `SystemAccessLogService`, `TLogger*`, dumps e dashboards). | Ao configurar auditoria em Models, log de SQL, log de requisições, logins ou gerar logs em arquivos TXT. |
| [**adianti-master-detail**](skills/adianti-master-detail/SKILL.md) | Guia completo de formulários Mestre-Detalhe no Adianti 8.7+ (`BootstrapFormBuilder` + `TDataGrid` com `generateHiddenFields`, `TFieldList`, recálculo e gravação atômica). | Ao criar ou manter telas de pedidos, vendas, orçamentos, ordens de serviço ou cadastros com subitens. |
| [**adianti-migration**](skills/adianti-migration/SKILL.md) | Motor de criação de Migrations PHP (V00x...). | Para versionar mudanças de banco de dados. |
| [**adianti-menuxml**](skills/adianti-menuxml/SKILL.md) | Registro de novas entradas no `system/menu.xml`. | Para tornar uma tela acessível na interface. |
| [**adianti-permission**](skills/adianti-permission/SKILL.md) | Repositório de comandos SQL de permissão. | Fonte de dados para Migrations e Menu. |
| [**adianti_persistence**](skills/adianti_persistence/SKILL.md) | Guia completo da camada de persistência Adianti 8 (`TRecord`, `TRepository`, `TCriteria`, `TTransaction`, `TDatabase` e padrões de Model). | Ao criar/alterar Models, relacionamentos, consultas ou agregações. |
| [**adianti-report**](skills/adianti-report/SKILL.md) | Guia completo para geração de Relatórios no Adianti 8.7+ (`TTableWriter` multiformato PDF/XLS/HTML/RTF, consultas SQL, Views, Faturas e HTML para PDF via Dompdf). | Ao criar relatórios tabulares, exportação de documentos, faturas, ordens de serviço ou recibos. |
| [**adianti-rest**](skills/adianti-rest/SKILL.md) | Guia para criação de serviços REST, RESTful e JWT. | Ao implementar ou consumir Web Services com ou sem segurança JWT. |
| [**adianti-skill-factory**](skills/adianti-skill-factory/SKILL.md) | Fábrica de automação para criar novas IA skills. | Para criar novos playbooks ou diretrizes para a IA. |
| [**madbuilder2adianti**](skills/madbuilder2adianti/SKILL.md) | Converte e audita Models geradas pelo MadBuilder v4 para o padrão nativo do Adianti Framework 8 (com script Python em lote). | Ao importar ou padronizar Models vindas do MadBuilder v4. |
| [**ag-kit-installer**](skills/ag-kit-installer/SKILL.md) | Instalador do Antigravity Kit (via Python/PowerShell). | Na configuração inicial de uma nova máquina. |
| [**pdf_to_markdown**](skills/pdf_to_markdown/SKILL.md) | Extrator de PDFs para formato Markdown. | Para ler manuais técnicos (ex: Adianti) e transformá-los em conhecimento. |
| [**formdin-migration-adianti**](skills/formdin-migration-adianti/SKILL.md) | Orquestrador completo para migração sequencial e coordenada de um módulo inteiro do FormDin 4 para o Adianti. | Ao realizar uma migração de ponta a ponta. |
| [**formdin-migration-constantes**](skills/formdin-migration-constantes/SKILL.md) | Guia completo para migrar constantes legadas (includes/constantes.php) do FormDin4 para a classe centralizada Constantes.class.php no Adianti. | Ao migrar constantes globais e de negócio do sistema legado. |
| [**formdin-migration-controller**](skills/formdin-migration-controller/SKILL.md) | Guia técnico para migração de controllers e regras de negócio de FormDin4 para Adianti. | Ao migrar lógica de negócio (controllers legadas). |
| [**formdin-migration-dao-model**](skills/formdin-migration-dao-model/SKILL.md) | Guia para migrar VOs, DAOs e Stored Procedures de FormDin4 para TRecord e PDO no Adianti. | Ao converter classes DAO/VO da persistência legada. |
| [**formdin-migration-menu**](skills/formdin-migration-menu/SKILL.md) | Guia para migração de menus legados (TMenuDhtmlx) do FormDin4 para o padrão de menu dinâmico no Adianti (MPDFT) usando TFormDinMenuBuilder. | Ao migrar o menu de navegação do sistema legado. |
| [**formdin-migration-servidorconfig**](skills/formdin-migration-servidorconfig/SKILL.md) | Guia de migração e criação da classe ServidorConfig de FormDin4 para o Adianti. | Ao migrar o arquivo de configuração de servidores legados. |
| [**formdin-migration-view**](skills/formdin-migration-view/SKILL.md) | Guia de de-para para conversão de telas legadas (TForm/TGrid) para Adianti Views (TPage/Datagrid). | Ao reescrever telas e formulários (modulos legados). |


## 🔄 Workflows Locais (`.agent/workflows/`)

Workflows são sequências de passos que guiam a IA em tarefas complexas.

*   [**`/pdf2md`**](workflows/pdf2md.md): Converte um arquivo PDF (manual ou livro) em um documento Markdown legível pela IA.

> [!TIP]
> **Fluxo de Trabalho Sugerido:** 
> 1. Use `adianti-codegen` para criar a tela. 
> 2. Use `adianti-permission` para registrar a tela no sistema. 
> 3. Se precisar consultar o manual do Adianti, use o workflow `/pdf2md`.

---

*Documentação atualizada por Antigravity em 29/03/2026.*
