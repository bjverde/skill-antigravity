---
name: adianti-menuxml
description: >
  Gerencia menus XML do Adianti Framework 8 (system/menu.xml, menu-public.xml, menu-top.xml,
  menu-bottom.xml): criação, edição e reorganização de itens e submenus (<menuitem>/<menu>),
  ícones FontAwesome (fas/far/fab + cores), Material Icons (mi:) e imagens estáticas (.png/.svg),
  parâmetros em <action> (#method, links externos, rotas amigáveis), tradução (_t{}), <mobile>,
  TXMLBreadCrumb e validação de permissões.
  TRIGGER: menu.xml, menu-public.xml, menu-top.xml, menu-bottom.xml, adicionar ao menu,
  criar submenu, editar menu, ícone do menu, imagem no menu, atalho barra superior, breadcrumb.
---

# Skill: Gerenciador de Menus XML (Adianti Framework 8)

> [!NOTE]
> Esta skill define os padrões completos para criar, editar e validar entradas nos arquivos de menu XML do Adianti Framework 8 (`system/menu.xml`, `menu-public.xml`, `menu-top.xml` e `menu-bottom.xml`), cobrindo hierarquia de submenus, tipos de `<action>`, ícones FontAwesome/Material Icons, **imagens estáticas** via `TImage`, responsividade mobile, breadcrumb (`TXMLBreadCrumb`) e pré-requisitos de permissão.

---

## 📐 Padrões Técnicos

### 1. Arquivos de Menu no Adianti Template

| Arquivo | Finalidade | Observação |
| :--- | :--- | :--- |
| `system/menu.xml` | Menu principal (usuários autenticados) | Filtrado automaticamente pelas permissões do usuário/grupo. |
| `system/menu-public.xml` | Menu da área pública (`public_view`) | Usado quando o sistema expõe páginas públicas + login/cadastro/reset. |
| `system/menu-top.xml` | Botões de atalho na barra superior | Suporta `<title>` (tooltip) e `<mobile>N</mobile>`; filtrado por permissão. |
| `system/menu-bottom.xml` | Botões de atalho na barra inferior | Mesma estrutura do `menu-top.xml`; filtrado por permissão. |
| `system/menu-top-public.xml` / `menu-bottom-public.xml` | Atalhos superior/inferior na área pública | Aplicável quando `public_view` está habilitado. |

### 2. Elementos e Atributos do XML

| Elemento | Obrigatório | Regra / Sintaxe | Exemplo |
| :--- | :---: | :--- | :--- |
| `label` *(atributo de `<menuitem>`)* | Sim | Texto em Pascal Case com espaços ou chave de tradução `_t{...}` / `_tf{...}`. | `label="Gerenciar"` ou `label="_t{Users}"` |
| `<menu>` *(aninhado em `<menuitem>`)* | Para grupos | Cria grupos e submenus em múltiplos níveis (**não existe** tag `<menugroup>`). | `<menuitem label="Clientes"><menu>...</menu></menuitem>` |
| `<icon>` | Recomendado | Aceita FontAwesome (`fas:`, `far:`, `fab:`, `fa:`), Material Icons (`mi:`) ou **imagem estática** (`.png`, `.svg`, URL) — renderizado por `TImage`. | `<icon>fas:users fa-fw #3B82F6</icon>` ou `<icon>app/images/logo.png</icon>` |
| `<action>` | Em nós folha | Controller, `Controller#method=onShow#param=val`, URL externa (`http://`/`https://`) ou rota amigável (`\rota`). | `<action>PessoaList#method=onShow</action>` |
| `<mobile>` | Não | Use `N` para ocultar o item em telas mobile (adiciona classe CSS `hide-mobile`). | `<mobile>N</mobile>` |
| `<title>` | Apenas atalhos | Texto de tooltip nos arquivos `menu-top.xml` e `menu-bottom.xml`. | `<title>Dashboard</title>` |

### 3. Opções de `<icon>`: FontAwesome, Material Icons e Imagens Estáticas

O `TMenuItem` instancia `<icon>` diretamente com `new TImage($icon)`, portanto **todos os formatos abaixo são nativamente suportados**:

| Tipo | Sintaxe em `<icon>` | HTML Gerado | Exemplo |
| :--- | :--- | :--- | :--- |
| **FontAwesome Solid (Padrão)** | `fas:<nome> fa-fw [#cor]` | `<i class="fas fa-<nome> fa-fw" style="color: #cor">` | `<icon>fas:users fa-fw #3B82F6</icon>` |
| **FontAwesome Regular / Brands** | `far:<nome> fa-fw [#cor]` / `fab:<nome> fa-fw [#cor]` | `<i class="far/fab fa-<nome> fa-fw">` | `<icon>fab:whatsapp fa-fw #16A34A</icon>` |
| **FontAwesome com cor + fundo** | `fas:<nome> fa-fw #corTexto#corFundo` | `color: #corTexto; background-color: #corFundo;` | `<icon>fas:star fa-fw #FFFFFF#2563EB</icon>` |
| **Material Icons** | `mi:<nome> [#cor]` | `<i class="material-icons">nome</i>` | `<icon>mi:dashboard #2563EB</icon>` |
| **Imagem estática (caminho completo)** | `app/images/<arquivo>` | `<img src="app/images/<arquivo>" border="0">` | `<icon>app/images/ico_welcome.png</icon>` |
| **Imagem estática (atalho em `app/images/`)** | `<arquivo>` *(se existir em `app/images/` ou `lib/adianti/images/`)* | `<img src="app/images/<arquivo>" border="0">` | `<icon>ico_certificado.svg</icon>` |
| **Imagem estática (URL externa / dinâmica)** | `https://...` ou `download.php?...` | `<img src="..." border="0">` | `<icon>https://exemplo.com/icon.png</icon>` |

> [!TIP]
> **Boas práticas com imagens estáticas no menu:**
> - Salve os ícones customizados (`.png` ou `.svg`) em `system/app/images/` e use dimensões consistentes (ex: `16x16px` ou `20x20px`) ou ajuste `.sidebar-link img { width: 18px; height: 18px; margin-right: 6px; }` no CSS do tema para manter o alinhamento com ícones `fa-fw`.
> - Se o arquivo informado não existir (nem começar com `fa:`/`fas:`/`far:`/`fab:`/`mi:`/`http`/`download.php`), o `TImage` renderiza um `<i>` vazio sem exibir erro.

### 4. Formatos de `<action>` e Regras de Permissão

| Tipo de Ação | Sintaxe em `<action>` | Comportamento | Verifica Permissão? |
| :--- | :--- | :--- | :---: |
| **Controller simples** | `<action>PessoaList</action>` | `index.php?class=PessoaList` | Sim (`PessoaList`) |
| **Controller + método / parâmetros** | `<action>PessoaList#method=onShow</action>` | Converte `#` em `&` (`index.php?class=PessoaList&method=onShow`) | Sim (usa apenas a parte antes do primeiro `#`) |
| **Ação estática (ex: logout)** | `<action>LoginForm#method=onLogout#static=1</action>` | Executa método estático sem recarregar página inteira | Sim (`LoginForm`) |
| **Link externo** | `<action>https://docs.exemplo.com</action>` | Abre em nova aba (`target="_blank"`) | **Não** |
| **Rota amigável (short URL)** | `<action>\home</action>` | Gera `href="home"` com `generator="adianti"` | Sim |

> [!IMPORTANT]
> - **Permissões e visibilidade de grupos pai:** um grupo pai (`<menuitem>` sem `<action>` e com `<menu>`) **só aparece no menu** se o usuário logado tiver permissão em pelo menos **1 item filho**.
> - **Integração com `TXMLBreadCrumb`:** telas que usam `new TXMLBreadCrumb('menu.xml', __CLASS__)` localizam a trilha pelo nome exato da classe em `<action>` (antes de `#`). Se a classe estiver escrita diferente (`Case Sensitive`), o breadcrumb não será encontrado.

---

## 🚀 Como Executar (Procedimento para o Agente)

### Passo 1: Validar Pré-Requisitos
Antes de editar `system/menu.xml` (ou `menu-top.xml` / `menu-bottom.xml`), verifique:
1. Se a classe Controller existe em `system/app/control/`.
2. Se já existe uma **Migration** ou registro de permissão (`system_program` / `system_group_program`) para a classe (consulte [adianti-permission](../adianti-permission/SKILL.md) e [adianti-migration](../adianti-migration/SKILL.md)).
   - Para links externos (`http://`/`https://`) ou itens em `menu-public.xml`, permissão em `system_program` não é necessária.
   - Se for uma tela autenticada sem permissão registrada, avise o usuário: *"Essa tela ainda não tem permissões no banco. Gostaria de criar a migration primeiro?"*

### Passo 2: Escolher o Arquivo e Posição na Hierarquia
- Em `system/menu.xml`, insira a nova entrada no grupo de negócio correspondente (ex.: `Clientes`, `Vendas`, `Financeiro`), mantendo separados os módulos nativos do sistema (`Administração`, `Logs`, `Comunicação`).
- Se o grupo ainda não existir, crie um `<menuitem label="Grupo">` contendo `<icon>` e um bloco `<menu>...</menu>` filho.

### Passo 3: Templates XML

#### Item Simples (com FontAwesome + método `onShow`, padrão do projeto)
```xml
<menuitem label="Lista de Preços">
  <action>ProdutoPrecosList#method=onShow</action>
  <icon>fas:tags fa-fw #16A34A</icon>
</menuitem>
```

#### Item com Imagem Estática (`.png` / `.svg`)
```xml
<menuitem label="Certificado Digital">
  <action>VendaCertificadoList#method=onShow</action>
  <icon>app/images/ico_certificado.svg</icon>
</menuitem>
```

#### Grupo / Submenu Hierárquico (múltiplos níveis)
```xml
<menuitem label="Cadastros">
  <icon>fas:folder-open fa-fw #3B82F6</icon>
  <menu>
    <menuitem label="Clientes">
      <action>PessoaList#method=onShow</action>
      <icon>fas:users fa-fw #0000CD</icon>
    </menuitem>
    <menuitem label="Configurações">
      <icon>fas:cogs fa-fw</icon>
      <menu>
        <menuitem label="Categorias">
          <action>CategoriaList#method=onShow</action>
          <icon>far:circle fa-fw</icon>
        </menuitem>
      </menu>
    </menuitem>
  </menu>
</menuitem>
```

#### Botão de Atalho (`system/menu-top.xml` ou `system/menu-bottom.xml`)
```xml
<menuitem label="Dashboard">
  <icon>fas:tachometer-alt fa-fw</icon>
  <action>DashboardGeral#method=onShow</action>
  <title>Dashboard</title>
  <mobile>N</mobile>
</menuitem>
```

---

## 🏁 Checklist de Conclusão

- [ ] A classe Controller referenciada em `<action>` (antes de `#`) existe em `system/app/control/` com grafia exata (`Case Sensitive`)?
- [ ] A permissão de acesso já foi registrada em `system_program`/`system_group_program` (ou o usuário foi avisado para criar a migration via [adianti-migration](../adianti-migration/SKILL.md))?
- [ ] A hierarquia usa apenas `<menuitem>` e `<menu>` aninhados (sem tags inválidas como `<menugroup>`) e o XML permanece bem formado?
- [ ] O `label` está em Pascal Case (ou `_t{...}`) e o `<icon>` usa prefixo válido (`fas:`/`far:`/`fab:`/`mi:` com `fa-fw`) ou caminho existente de imagem estática (`app/images/...`)?
- [ ] Em itens de barra de atalho (`menu-top.xml`/`menu-bottom.xml`), foram avaliados `<title>` e `<mobile>N</mobile>` quando apropriado?
