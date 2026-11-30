---
name: Adianti Persistence
description: Guia completo sobre a camada de persistência do Adianti Framework 8 (TRecord, TRepository, TCriteria, TTransaction, TDatabase, relacionamentos, agregações, hooks, soft delete e padrões de Model do projeto).
---

# Adianti Framework Persistence Model

Este guia cobre a camada de persistência orientada a objetos do Adianti Framework 8 (padrões Active Record e Repository) combinada às convenções obrigatórias de Models do projeto.

> [!TIP]
> Para o guia completo de auditoria e logs do sistema (`SystemChangeLogTrait`, `slog`/`SystemSqlLogService`, `SystemRequestLogService`, `SystemAccessLogService`, `TLogger*`, dumps e painéis de monitoramento), consulte a skill dedicada [adianti-log](../adianti-log/SKILL.md).

## 📚 Referências Sob Demanda (`references/`)

Leia o arquivo específico abaixo apenas quando a tarefa exigir detalhes avançados do respectivo tópico:

| Quando consultar | Arquivo de Referência |
| :--- | :--- |
| Conexões multi-banco, `'slog'` (Log de SQL), multi-database (`unit_database`), `openFake`, PDO/Prepared Statements manuais, `TDatabase` (DDL/DML/`getData`) e Logs (`TLogger*`, `setLoggerFunction`, `dump`) | [connections_transactions.md](./references/connections_transactions.md) |
| Filtros avançados (`TCriteria`/`TFilter`, `OR`, `BETWEEN`, `IN`, `NOESC:`), `setProperties`/`resetProperties` em paginação, `select()`, `take`/`skip`, subqueries seguras `:[{$var}]:`, `getIndexedArray()`, agregações (`sumBy`/`groupBy`), batch `update`/`delete` e `transform()` | [queries_collections.md](./references/queries_collections.md) |
| Encapsulamento (`set_<campo>` + `$this->data`), Readers/Writers em `addAttribute()`, Soft Delete (`DELETEDBY`, `withTrashed`, `restore`), auditoria/multiunidade (`CREATEDIN`, `PREFILTERS`, `isCreatedBySessionUser`), `SystemChangeLogTrait`, Models sobre Views SQL, `CACHECONTROL`/`SEQUENCE`, `checkDependencies()`, `toArray`/`fromArray`/`toJson`, `render`/`evaluate`, Composição (`*Composite`), Agregação (`*Aggregate`), **Autorrelacionamento (hierarquia/árvore)** e atalhos (`hasMany`, `filterMany`, `belongsToMany`) | [record_relationships.md](./references/record_relationships.md) |
| Exemplo PHP completo de Model no padrão do projeto | [PessoaExample.php](./examples/PessoaExample.php) |

---

## 1. Configuração de Conexão (`app/config`)

As conexões são definidas em arquivos PHP em `app/config/` que retornam um array (prefira `.php` em vez de `.ini` por segurança). Sempre habilite `'prep' => "1"` (Prepared Statements).

```php
// app/config/erpcertificadodigital.php
<?php
return [
    'host' => "127.0.0.1",
    'port' => "",
    'name' => "gestaocd",
    'user' => "usuario_db",
    'pass' => "senha_segura",
    'type' => "mysql",
    'prep' => "1",
    'char' => "utf8mb4",
    'zone' => "America/Sao_Paulo",
    // 'slog' => "SystemSqlLogService" // Opcional (Template): registra SQLs em system_sql_log
];
```

> [!TIP]
> Para parâmetros de outros bancos (`sqlite`, `pgsql`, `mssql`/`sqlsrv`, `oracle`, `fbird`), multi-database por unidade (`TTransaction::open('unit_database')`), `TTransaction::openFake()`, PDO manual e `TDatabase` (incluindo `TDatabase::getData()`), consulte [connections_transactions.md](./references/connections_transactions.md).

---

## 2. Definindo um Modelo (`TRecord`)

Toda classe de modelo deve ficar em `app/model/` (ou subdiretório por módulo) e estender `TRecord`. Mantenha consultas e regras de domínio na camada de modelo/serviço — evite espalhar SQL diretamente em controladores de página.

> [!NOTE]
> **Models sobre Views SQL (somente leitura):** para relatórios e consultas complexas com múltiplos `JOIN`/subqueries, o livro recomenda criar uma `VIEW` no banco e mapear um `TRecord` sobre ela (`const TABLENAME = 'view_...'`). Nesse caso, as regras de escrita/auditoria (`CREATEDAT`, `UPDATEDAT`, `DELETEDAT`, `CREATEDBY` etc.) não se aplicam. Veja exemplo em [record_relationships.md](./references/record_relationships.md).

### 2.1. Políticas de Chave Primária (`IDPOLICY`)

| Valor | Comportamento |
| :--- | :--- |
| `'serial'` | Delega a geração ao banco de dados (`AUTO_INCREMENT` / `SERIAL` / `SEQUENCE`). |
| `'max'` | Calcula `MAX(id) + 1` antes de inserir. |
| `'uuid'` | Gera um identificador universal aleatório (UUID v4). |
| `'uuid7'` | Gera um UUID v7 (ordenável por tempo). |

### 2.2. Campos Automáticos (Timestamps, Usuário e Unidade)

> [!NOTE]
> As constantes de auditoria de usuário e unidade (`CREATEDBY`, `UPDATEDBY`, `DELETEDBY`, `USERBYATT` e `CREATEDIN`) dependem das variáveis de sessão do projeto **Template** (`userid`, `login`, `usercustomcode`, `userunitid`).

| Constante | Comentário Padrão (`PessoaExample.php`) | Origem do valor |
| :--- | :--- | :--- |
| `CREATEDBY` | `// Auditoria automática de usuário que incluiu o registro` | Sessão conforme `USERBYATT` |
| `CREATEDAT` | `// Auditoria automática de data e hora de inclusão do registro` | `date(...)` |
| `UPDATEDBY` | `// Auditoria automática de usuário que alterou o registro` | Sessão conforme `USERBYATT` |
| `UPDATEDAT` | `// Auditoria automática de data e hora de alteração do registro` | `date(...)` |
| `DELETEDBY` | `// Auditoria automática de usuário que excluiu o registro (softdelete)` | Sessão conforme `USERBYATT` (com `DELETEDAT`) |
| `DELETEDAT` | `// Auditoria automática de data e hora de exclusão do registro (softdelete)` | `date(...)` (habilita Soft Delete) |
| `CREATEDIN` | `// Grava TSession::getValue('userunitid') no INSERT` | `TSession::getValue('userunitid')` (Template) |
| `//const USERBYATT` | `// 'userid' (padrão) \| 'login' \| 'usercustomcode'` — **comentada** quando usa o padrão `'userid'`; descomente apenas para `'login'` ou `'usercustomcode'`. | `TSession::getValue(USERBYATT)` (Template) |

### 2.3. Estrutura Obrigatória de um Modelo no Projeto

> [!IMPORTANT]
> Ao criar um modelo no projeto, **TODOS** os elementos abaixo devem ser incluídos quando aplicável, **com os comentários padrão e na ordem exata definida em [PessoaExample.php](./examples/PessoaExample.php)**.

A ordem padrão de uma Model completa é:
1. **Constantes de tabela:** `TABLENAME`, `PRIMARYKEY`, `IDPOLICY` (`// {max, serial, uuid, uuid7}`)
2. **Constantes de auditoria de usuário e timestamps (em pares BY/AT, nessa ordem):** `CREATEDBY`, `CREATEDAT`, `UPDATEDBY`, `UPDATEDAT`, `DELETEDBY`, `DELETEDAT` — todas com os comentários exatos de [PessoaExample.php](./examples/PessoaExample.php)
3. **Constante de unidade e `USERBYATT` comentada (Template, nessa ordem):**
   - `CREATEDIN` (`// Grava TSession::getValue('userunitid') no INSERT`)
   - `//const USERBYATT  = 'userid';       // 'userid' (padrão) | 'login' | 'usercustomcode'` *(comentada quando usar o padrão `'userid'`)*
4. **Propriedades `private` tipadas** para cada FK/associação
5. **Construtor** com `addAttribute()` para **TODAS** as colunas da tabela na ordem exata de [PessoaExample.php](./examples/PessoaExample.php):
   - FKs de domínio (`*_id`, exceto unidade/auditoria) → campos normais → coluna de `CREATEDIN` (`system_unit_id`) → timestamps (`CREATEDAT`, `UPDATEDAT`, `DELETEDAT`) → auditoria de usuário (`CREATEDBY`, `UPDATEDBY`, `DELETEDBY`)
6. **Métodos `set_`/`get_`** para cada FK (associação N:1 com Lazy Load)
7. **Métodos de coleção** (`get<Entidade>s()`) para relações 1:N
8. **Métodos `_to_string`** (Virtual Data) para exibição de dados relacionados em DataGrids
9. **Validação de integridade na exclusão** (`parent::checkDependencies()` em `delete()` ou hook `onBeforeDelete($object)`)

### 2.4. Exemplo Resumido de Modelo

```php
class Pessoa extends TRecord
{
    const TABLENAME  = 'pessoa';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'serial'; // {max, serial, uuid, uuid7}

    const CREATEDBY  = 'created_by'; // Auditoria automática de usuário que incluiu o registro
    const CREATEDAT  = 'created_at'; // Auditoria automática de data e hora de inclusão do registro
    const UPDATEDBY  = 'updated_by'; // Auditoria automática de usuário que alterou o registro
    const UPDATEDAT  = 'updated_at'; // Auditoria automática de data e hora de alteração do registro
    const DELETEDBY  = 'deleted_by'; // Auditoria automática de usuário que excluiu o registro (softdelete)
    const DELETEDAT  = 'deleted_at'; // Auditoria automática de data e hora de exclusão do registro (softdelete)

    const CREATEDIN  = 'system_unit_id'; // Grava TSession::getValue('userunitid') no INSERT
    //const USERBYATT  = 'userid';       // 'userid' (padrão) | 'login' | 'usercustomcode'

    // Propriedades tipadas para cada FK/associação
    private SystemUnit $system_unit;
    private TipoCliente $tipo_cliente;

    public function __construct($id = NULL, $callObjectLoad = TRUE)
    {
        parent::__construct($id, $callObjectLoad);
        // TODAS as colunas da tabela, na ordem exata de PessoaExample.php
        parent::addAttribute('tipo_cliente_id');
        parent::addAttribute('nome');
        parent::addAttribute('documento');
        parent::addAttribute('email');
        parent::addAttribute('system_unit_id');
        parent::addAttribute('created_at');
        parent::addAttribute('updated_at');
        parent::addAttribute('deleted_at');
        parent::addAttribute('created_by');
        parent::addAttribute('updated_by');
        parent::addAttribute('deleted_by');
    }

    public function set_tipo_cliente(TipoCliente $object)
    {
        $this->tipo_cliente = $object;
        $this->tipo_cliente_id = $object->id;
    }

    public function get_tipo_cliente()
    {
        if (empty($this->tipo_cliente))
            $this->tipo_cliente = new TipoCliente($this->tipo_cliente_id);
        return $this->tipo_cliente;
    }

    public function getPessoaEnderecos()
    {
        $criteria = new TCriteria;
        $criteria->add(new TFilter('pessoa_id', '=', $this->id));
        return PessoaEndereco::getObjects($criteria);
    }
}
```

> [!TIP]
> Para **Encapsulamento** (`set_<campo>` gravando em `$this->data`), **Readers/Writers** em `addAttribute()`, **conversões** (`toArray`, `fromArray`, `toJson`) e **`render()`/`evaluate()`**, consulte [record_relationships.md](./references/record_relationships.md).

---

## 3. Operações CRUD Básicas e Transações

Use `TTransaction::open()` para escrita e `TTransaction::openFake()` para operações **somente leitura** (sem `BEGIN`/`COMMIT`).

```php
try
{
    TTransaction::open('erpcertificadodigital');

    // Create (instância + store)
    $p = new Pessoa;
    $p->nome = 'João Silva';
    $p->store();

    // Create (atalho estático que instancia e já chama store)
    $p2 = Pessoa::create(['nome' => 'Maria Souza']);

    // Load / Find / First / Last
    $p = new Pessoa(1);    // Lança exceção se não encontrar
    $p = Pessoa::find(1);  // Retorna FALSE se não encontrar
    $primeiro = Pessoa::first();
    $ultimo   = Pessoa::last();

    // Update
    if ($p) {
        $p->nome = 'João Alterado';
        $p->store();
    }

    // Delete (física ou lógica se DELETEDAT estiver definido)
    $p->delete();             // Exclui objeto já carregado
    (new Pessoa)->delete(1);  // Exclui direto por ID sem carregar (delete NÃO é estático)

    // Soft Delete: incluir registros excluídos logicamente
    $todos = Pessoa::withTrashed()->where('tipo_cliente_id', '=', 1)->load();

    TTransaction::close();
}
catch (Exception $e)
{
    TTransaction::rollback();
    new TMessage('error', $e->getMessage());
}
```

> [!CAUTION]
> `TRecord::delete($id = NULL)` é um **método de instância** — nunca chame `Pessoa::delete(1)` estaticamente (gera erro fatal no PHP 8). Use `(new Pessoa)->delete(1)` ou `Pessoa::where('id', '=', 1)->delete()`.

---

## 4. Filtragem, Coleções e Agregações (`TCriteria`, `TRepository` e Fluent API)

```php
// Via TCriteria + TRepository
$criteria = new TCriteria;
$criteria->add(new TFilter('tipo_cliente_id', '=', 1));
$criteria->setProperty('order', 'nome');
$criteria->setProperty('limit', 10);
$criteria->setProperty('offset', 0);

$repository = new TRepository('Pessoa');
$pessoas = $repository->load($criteria);
$total   = $repository->count($criteria);

// Via Fluent API (atalhos estáticos em TRecord)
$pessoas = Pessoa::select('id', 'nome')
                 ->where('tipo_cliente_id', '=', 1)
                 ->orderBy('nome', 'asc')
                 ->take(10)
                 ->skip(0)
                 ->load();

$count = Pessoa::where('cidade_id', '=', 4)->count();
$lista = Pessoa::orderBy('nome')->getIndexedArray('id', 'nome');
```

> [!TIP]
> Para operadores avançados (`OR_OPERATOR`, critérios compostos, `BETWEEN`, `IN`, `IS NOT NULL`, `NOESC:`), subqueries seguras com `:[{$var}]:`, agregações (`sumBy`, `countDistinctBy`, `maxBy`, `groupBy`, `sumByAnd`), batch `update`/`delete` e `transform()`, consulte [queries_collections.md](./references/queries_collections.md).

---

## 5. Relacionamentos

### 5.1. Associação (N:1) — Lazy Load com `set_`/`get_`

Para cada coluna FK (`*_id`), declare a propriedade `private` tipada e o par `set_<nome>()` / `get_<nome>()`:

```php
private TipoCliente $tipo_cliente;

public function set_tipo_cliente(TipoCliente $object)
{
    $this->tipo_cliente = $object;
    $this->tipo_cliente_id = $object->id;
}

public function get_tipo_cliente()
{
    if (empty($this->tipo_cliente))
        $this->tipo_cliente = new TipoCliente($this->tipo_cliente_id);
    return $this->tipo_cliente;
}
```

### 5.2. Composição (1:N), Agregação (N:N) e Atalhos

- **Composição (1:N):** prefira métodos Lazy (`getPessoaEnderecos()` / `add<Parte>()`) para evitar carga desnecessária; quando precisar de Eager Loading, sobrescreva `load()`, `store()` e `delete()` usando `parent::loadComposite()`, `parent::saveComposite()` e `parent::deleteComposite()`.
- **Agregação (N:N):** gerenciada via tabela associativa com `parent::loadAggregate()`, `parent::saveAggregate()` e `parent::deleteComposite()` (remove apenas os vínculos, nunca os registros agregados).
- **Autorrelacionamento (Hierarquia/Árvore):** FK apontando para a própria tabela (`*_pai_id`) com propriedade nullable (`?Classe`), checagem `!empty($this->..._id)` no getter, bloqueio de autorreferência no setter, `checkDependencies()` em `delete()` e **sempre Lazy Loading** (nunca `loadComposite` recursivo).
- **Atalhos nativos (sem criar métodos na Model):** `hasMany()`, `filterMany()->where()->load()` (1:N) e `belongsToMany()` (N:N).

> [!TIP]
> Veja exemplos completos e assinaturas de parâmetros em [record_relationships.md](./references/record_relationships.md).

### 5.3. Métodos `_to_string` (Virtual Data — Padrão Adianti Builder)

Usados para exibir colunas de tabelas relacionadas em DataGrids.

> [!IMPORTANT]
> **OBRIGATÓRIOS** em modelos exibidos em listagens com colunas de tabelas relacionadas. Sem eles, o Adianti Builder / DataGrid não consegue renderizar ou filtrar essas colunas virtuais.

**Padrão de nomenclatura:** `<tabela_filha>_<fk_da_filha>_to_string`

```php
public function set_pessoa_endereco_cidade_to_string($pessoa_endereco_cidade_to_string)
{
    if (is_array($pessoa_endereco_cidade_to_string))
    {
        $values = Cidade::where('id', 'in', $pessoa_endereco_cidade_to_string)->getIndexedArray('nome', 'nome');
        $this->pessoa_endereco_cidade_to_string = implode(', ', $values);
    }
    else
    {
        $this->pessoa_endereco_cidade_to_string = $pessoa_endereco_cidade_to_string;
    }

    $this->vdata['pessoa_endereco_cidade_to_string'] = $this->pessoa_endereco_cidade_to_string;
}

public function get_pessoa_endereco_cidade_to_string()
{
    if (!empty($this->pessoa_endereco_cidade_to_string))
    {
        return $this->pessoa_endereco_cidade_to_string;
    }

    $values = PessoaEndereco::where('pessoa_id', '=', $this->id)->getIndexedArray('cidade_id', '{cidade->nome}');
    return implode(', ', $values);
}
```

---

## 6. Hook Methods, Log de Alterações e Verificação de Dependências

Interceptam o ciclo de vida da persistência em qualquer subclasse de `TRecord`:

| Hook | Momento de execução |
| :--- | :--- |
| `onBeforeLoad($id)` / `onAfterLoad($object)` | Antes / após carregar um registro |
| `onBeforeStore($object)` / `onAfterStore($object)` | Antes / após salvar um registro |
| `onBeforeDelete($object)` / `onAfterDelete($object)` | Antes / após excluir um registro |

### Log Automático de Alterações na Model (`SystemChangeLogTrait` — Template)

No Template, o log de histórico de mudanças (valor antigo vs. novo em `system_change_log`) **não é global** — ele é habilitado por Model:

```php
class Pessoa extends TRecord
{
    const TABLENAME  = 'pessoa';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'serial';

    use SystemChangeLogTrait; // Registra INSERT, UPDATE e DELETE/Soft Delete em system_change_log
}
```

> [!CAUTION]
> `SystemChangeLogTrait` implementa internamente `onBeforeStore($object)`, `onAfterStore($object)` e `onAfterDelete($object)`. Se a mesma Model declarar um desses métodos manualmente, o Trait será sobrescrito e o log deixará de gravar — use alias de Trait (ver [record_relationships.md](./references/record_relationships.md)).

### Verificação de Dependências na Exclusão

```php
// Opção 1 (nativa do Adianti): gera mensagem amigável automática com contagem
public function delete($id = NULL)
{
    $id = isset($id) ? $id : $this->id;
    parent::checkDependencies('VendaCertificado', 'pessoa_id', $id, 'Venda de Certificado');
    parent::delete($id);
}

// Opção 2 (via hook): para regras de negócio personalizadas
public function onBeforeDelete($object)
{
    if (ItemRelacionado::where('parent_id', '=', $this->id)->first()) {
        throw new Exception('Não é possível excluir este registro pois ele possui itens relacionados.');
    }
}
```

---

## 7. Logs e Debug de Transações

- `TTransaction::dump()` (tela) ou `TTransaction::dump('tmp/sql.log')` (arquivo)
- `TTransaction::setLogger(new TLoggerTXT('tmp/log.txt'))` (ou `TLoggerSTD`, `TLoggerHTML`, `TLoggerXML`)
- `TTransaction::setLoggerFunction(fn($msg) => ...)` e `TTransaction::log('mensagem')`

Detalhes completos em [connections_transactions.md](./references/connections_transactions.md).

---

## 8. Checklist para Criação de Modelo

Ao criar um novo modelo `TRecord`, garanta que **TODOS** os itens abaixo sejam atendidos:

- [ ] Constantes com os comentários e ordem exata de [PessoaExample.php](./examples/PessoaExample.php): `TABLENAME`, `PRIMARYKEY`, `IDPOLICY` → `CREATEDBY`, `CREATEDAT`, `UPDATEDBY`, `UPDATEDAT`, `DELETEDBY`, `DELETEDAT` → `CREATEDIN`, `//const USERBYATT`
- [ ] `//const USERBYATT  = 'userid';       // 'userid' (padrão) | 'login' | 'usercustomcode'` incluída **comentada** (ou ativa apenas se usar `'login'`/`'usercustomcode'`) quando houver auditoria de usuário no Template
- [ ] Propriedade `private <Tipo> $nome` declarada para cada FK
- [ ] `addAttribute()` chamado para **TODAS** as colunas da tabela na ordem de [PessoaExample.php](./examples/PessoaExample.php): FKs de domínio → campos normais → `CREATEDIN` → `CREATEDAT`/`UPDATEDAT`/`DELETEDAT` → `CREATEDBY`/`UPDATEDBY`/`DELETEDBY`
- [ ] Métodos `set_<nome>()` e `get_<nome>()` implementados para cada FK/associação
- [ ] Métodos `get<Entidade>s()` implementados para cada relação 1:N
- [ ] Métodos `_to_string` (`set_`/`get_` com `$this->vdata[...]`) implementados para virtual data de tabelas filhas e suas FKs
- [ ] Verificação de dependências via `parent::checkDependencies()` ou hook `onBeforeDelete($object)` (quando houver vínculos)
- [ ] `use SystemChangeLogTrait;` adicionado quando a tabela exigir auditoria de histórico de alterações (sem sobrescrever os hooks do Trait)
- [ ] Se a Model for sobre uma **View SQL** (somente leitura), omitir constantes de escrita/auditoria e não expor `store()`/`delete()`
