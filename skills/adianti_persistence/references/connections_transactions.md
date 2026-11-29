# Conexões, Transações, Logs e `TDatabase`

Referência detalhada para configuração de bancos, controle de transações (`TTransaction`), queries PDO manuais, registro de logs e operações de baixo nível (`TDatabase`) no Adianti Framework 8.

---

## 1. Configuração de Conexões (`app/config/*.php`)

Cada banco de dados deve possuir seu próprio arquivo PHP em `app/config/` retornando um array de configuração.

> [!IMPORTANT]
> **Segurança:** Prefira arquivos `.php` em vez de `.ini` (legado pré-8.0). Se usar `.ini`, o módulo Apache `mod_rewrite` **precisa** estar habilitado para que o `.htaccess` bloqueie leitura externa de `app/config`. Sempre defina `'prep' => "1"` para habilitar Prepared Statements automaticamente.

### Bancos Homologados e Parâmetros Específicos

| SGBD | `type` | Parâmetros extras relevantes |
| :--- | :--- | :--- |
| **MySQL / MariaDB** | `mysql` | `char` (ex: `utf8mb4`), `zone` (ex: `America/Sao_Paulo`), `host` pode ser IP ou socket (`localhost:/var/run/mysqld/mysqld.sock`) |
| **PostgreSQL** | `pgsql` | `port` padrão `5432` (pode ficar vazio) |
| **SQLite** | `sqlite` | `name` aponta para o arquivo `.db` (requer permissão de escrita no arquivo e diretório); `host`/`user`/`pass` vazios |
| **SQL Server** | `mssql`, `dblib` ou `sqlsrv` | `ntyp => "1"` (apenas `sqlsrv`, retorna int/float nativos), `opts => ";ENCRYPT=yes;trustServerCertificate=true"` (PHP 8 + driver MS) |
| **Oracle** | `oracle` | `char => "AL32UTF8"`, `flow => "1"` (atributos em lowercase), `date => "YYYY-MM-DD"`, `time => "YYYY-MM-DD HH:MI:SS.FF"`, `nsep => ",."`, ou `tns` |
| **Firebird** | `fbird` | `name` com caminho do `.fdb` |

### Exemplos de Arquivos de Conexão

```php
// app/config/database_mysql.php
<?php
return [
    'host' => "127.0.0.1",
    'port' => "",
    'name' => "meu_banco",
    'user' => "usuario",
    'pass' => "senha_segura",
    'type' => "mysql",
    'prep' => "1",
    'char' => "utf8mb4",
    'zone' => "America/Sao_Paulo",
    'slog' => "SystemSqlLogService" // Opcional (Template): registra SQLs em system_sql_log
];
```

> [!TIP]
> **Log global de SQL por banco (`slog` — Cap. 6.5.5):** adicionar `'slog' => "SystemSqlLogService"` no arquivo de conexão ativa o registro automático de comandos SQL na tabela `system_sql_log` para aquela base específica. Também é possível informar uma classe customizada que implemente `AdiantiLoggerInterface` (método `write($message)`).

### Conexão Dinâmica Multi-database por Unidade (Template — Cap. 6.3.2)

Quando `multiunit => '1'` e `multi_database => '1'` estiverem ativos em `app/config/application.php`, a unidade selecionada no login disponibiliza `TSession::getValue('unit_database')` e o conector dinâmico `app/config/unit_database.php`:

```php
// Ambas as formas conectam ao banco vinculado à unidade logada
TTransaction::open(TSession::getValue('unit_database'));
TTransaction::open('unit_database');
```

```php
// app/config/database_sqlite.php
<?php
return [
    'host' => "",
    'port' => "",
    'name' => "app/database/samples.db",
    'user' => "",
    'pass' => "",
    'type' => "sqlite",
    'prep' => "1"
];
```

---

## 2. Controle de Transações (`TTransaction`)

Toda operação de banco deve ocorrer dentro de uma transação aberta por `TTransaction`, sempre protegida por `try / catch`.

### Métodos Principais

| Método | Uso |
| :--- | :--- |
| `TTransaction::open('db')` | Abre transação completa (`BEGIN` / `COMMIT`). Retorna o objeto `PDO`. |
| `TTransaction::openFake('db')` | Abre **conexão somente leitura** (sem `BEGIN`/`COMMIT`). Ideal para consultas e relatórios que não alteram dados. |
| `TTransaction::open(NULL, $dbArray)` | Abre conexão manual passando o array de configuração dinamicamente (evite espalhar credenciais no código). |
| `TTransaction::get()` | Retorna o objeto `PDO` da transação ativa. |
| `TTransaction::close()` | Efetiva (`COMMIT`) e fecha a transação atual. |
| `TTransaction::rollback()` | Desfaz (`ROLLBACK`) todas as operações da transação em caso de erro. |
| `TTransaction::getDatabase()` | Retorna o nome da conexão ativa (útil dentro de Models/Services). |
| `TTransaction::getDatabaseInfo()` | Retorna o array com os metadados da conexão ativa. |

### Transação Somente Leitura (`openFake`)

```php
try
{
    TTransaction::openFake('erpcertificadodigital');

    $pessoas = Pessoa::where('tipo_cliente_id', '=', 1)->load();

    TTransaction::close();
}
catch (Exception $e)
{
    new TMessage('error', $e->getMessage());
}
```

### Conexão Manual Dinâmica

```php
$db = [
    'host' => '127.0.0.1',
    'port' => '3306',
    'name' => 'banco_externo',
    'user' => 'usuario',
    'pass' => 'senha',
    'type' => 'mysql',
    'prep' => '1',
];

TTransaction::open(NULL, $db);
$conn = TTransaction::get();
// ...
TTransaction::close();
```

---

## 3. Queries Manuais com PDO e Prepared Statements

> [!IMPORTANT]
> Prefira sempre `TRecord` / `TRepository` dentro da camada de modelo. Recorra a queries PDO manuais apenas para consultas complexas/analíticas e **sempre** utilize Prepared Statements quando houver parâmetros externos.

```php
try
{
    TTransaction::openFake('erpcertificadodigital');
    $conn = TTransaction::get();

    // Consulta simples (sem parâmetros de usuário)
    $result = $conn->query('SELECT id, nome FROM pessoa ORDER BY id');

    // Consulta segura com Prepared Statements
    $sth = $conn->prepare('SELECT id, nome FROM pessoa WHERE id >= ? AND id <= ?');
    $sth->execute([3, 12]);
    $rows = $sth->fetchAll(PDO::FETCH_ASSOC);

    TTransaction::close();
}
catch (Exception $e)
{
    TTransaction::rollback();
    new TMessage('error', $e->getMessage());
}
```

---

## 4. Registro de Logs de SQL (`TTransaction` + `TLogger*`)

Logs de transação servem principalmente para **debug** (auditoria de produção deve usar os recursos do Template).

| Recurso | Comportamento |
| :--- | :--- |
| `TTransaction::setLogger(new TLoggerTXT('/tmp/log.txt'))` | Grava SQLs em arquivo texto. |
| `TTransaction::setLogger(new TLoggerSTD)` | Exibe SQLs na saída padrão (tela). |
| `TTransaction::setLogger(new TLoggerHTML('/tmp/log.html'))` | Grava SQLs em formato HTML. |
| `TTransaction::setLogger(new TLoggerXML('/tmp/log.xml'))` | Grava SQLs em formato XML. |
| `TTransaction::log('mensagem')` | Escreve uma mensagem manual no log ativo. |
| `TTransaction::setLoggerFunction(Closure $fn)` | Direciona cada mensagem/SQL para uma função anônima. |
| `TTransaction::dump()` | Atalho para exibir SQLs em tela. |
| `TTransaction::dump('/tmp/log.txt')` | Atalho para gravar o dump de SQLs em arquivo. |

```php
TTransaction::open('erpcertificadodigital');

// Opção 1: Logger em arquivo + mensagem manual
TTransaction::setLogger(new TLoggerTXT('tmp/sql_debug.log'));
TTransaction::log('** Inserindo cliente');

// Opção 2: Função anônima (callback)
TTransaction::setLoggerFunction(function ($message) {
    echo $message . '<br>';
});

// Opção 3: Atalho dump (tela ou arquivo)
TTransaction::dump();                  // tela
TTransaction::dump('tmp/sql_dump.log'); // arquivo

TTransaction::close();
```

---

## 5. Operações de Baixo Nível com `TDatabase`

A classe `TDatabase` permite executar operações DDL e DML diretamente sobre uma conexão `PDO` retornada por `TTransaction::open()`.

> [!TIP]
> Para alterações estruturais permanentes de banco de dados (schema/DDL), utilize a skill **`adianti-migration`** do projeto. Use `TDatabase` em scripts de setup, testes, migrations ou rotinas administrativas pontuais.

### DDL (Estrutura de Tabelas)

```php
$conn = TTransaction::open('samples');

// Apagar tabela ($ifexists = true adiciona IF EXISTS)
TDatabase::dropTable($conn, 'city', true);

// Criar tabela
TDatabase::createTable($conn, 'city', [
    'id'   => 'int',
    'name' => 'varchar(100)'
]);

// Adicionar coluna ($conn, $table, $column, $type, $options)
TDatabase::addColumn($conn, 'city', 'obs', 'varchar(100)', '');

// Remover coluna
TDatabase::dropColumn($conn, 'city', 'obs');

// Executar DDL arbitrário (ex: índice)
TDatabase::execute($conn, 'CREATE INDEX city_name_idx ON city(name)');

TTransaction::close();
```

### DML (Dados em Baixo Nível)

```php
$conn = TTransaction::open('samples');

// Inserir linha direta (4º parâmetro opcional: $avoid_criteria)
TDatabase::insertData($conn, 'city', [
    'id'   => 1,
    'name' => 'New York'
]);

// Update em lote com TCriteria
$criteria = TCriteria::create(['vendor_id' => 10]);
$values   = ['obs' => 'new obs'];
TDatabase::updateData($conn, 'product', $values, $criteria);

// Limpar tabela (ou excluir com TCriteria opcional no 3º parâmetro)
TDatabase::clearData($conn, 'city');
TDatabase::clearData($conn, 'city', TCriteria::create(['state_id' => 99]));

// Comando SQL arbitrário
TDatabase::execute($conn, 'UPDATE product SET sale_price = sale_price * 1.3');

// Consulta SQL parametrizada com Prepared Statements (Cap. 4.10.2)
// Assinatura: getData($conn, $query, $mapping = null, $prepared_values = null, ?Closure $action = null)
$query = "SELECT cs.id AS 'id', cs.name AS 'name', ct.name AS 'category_name'
            FROM customer cs, category ct
           WHERE cs.category_id = ct.id AND cs.city_id = :city_id";

$rows = TDatabase::getData($conn, $query, null, ['city_id' => $city_id]);

TTransaction::close();
```
