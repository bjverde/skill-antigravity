# Schemas de Banco de Dados, Índices e Configurações de Log

Este documento contém os scripts DDL oficiais, detalhes de colunas e recomendações de manutenção para a base de dados de log no **Adianti Framework 8.7+**.

---

## 1. Configuração da Conexão de Log (`app/config/log.php`)

Por padrão, o Adianti Template mantém os logs em um banco isolado para não poluir nem degradar a performance das bases transacionais de negócio.

### 1.1. Configuração SQLite (Padrão de Desenvolvimento)

```php
// app/config/log.php
<?php
return [
    'host'  => "",
    'port'  => "",
    'name'  => "app/database/log.db",
    'user'  => "",
    'pass'  => "",
    'type'  => "sqlite",
    'prep'  => "1"
];
```

### 1.2. Configuração MySQL / MariaDB (Recomendado para Produção)

```php
// app/config/log.php
<?php
return [
    'host'  => "127.0.0.1",
    'port'  => "3306",
    'name'  => "gestaocd_log",
    'user'  => "usr_gestaocd",
    'pass'  => "senha_forte_log",
    'type'  => "mysql",
    'prep'  => "1",
    'char'  => "utf8mb4",
    'zone'  => "America/Sao_Paulo"
];
```

### 1.3. Configuração PostgreSQL (Recomendado para Produção)

```php
// app/config/log.php
<?php
return [
    'host'  => "127.0.0.1",
    'port'  => "5432",
    'name'  => "gestaocd_log",
    'user'  => "usr_gestaocd",
    'pass'  => "senha_forte_log",
    'type'  => "pgsql",
    'prep'  => "1"
];
```

> [!CAUTION]
> **Nunca remova o arquivo `app/config/log.php`**, pois os serviços de log (`SystemChangeLogService`, `SystemSqlLogService`, `SystemRequestLogService` e `SystemAccessLogService`) verificam e acionam `TTransaction::open('log')`.

---

## 2. DDL Oficial das Tabelas de Log (`log.sql`)

Abaixo estão as definições padrão das 6 tabelas de log do Adianti Template:

```sql
-- 1. Auditoria de Alterações em Campos de Models (TRecord)
CREATE TABLE system_change_log (
    id int PRIMARY KEY NOT NULL,
    logdate varchar(20),
    login varchar(256),
    tablename varchar(256),
    primarykey varchar(256),
    pkvalue varchar(256),
    operation varchar(256),      -- 'created', 'changed', 'deleted'
    columnname varchar(256),
    oldvalue text,
    newvalue text,
    access_ip varchar(256),
    transaction_id varchar(256), -- Identificador único da transação PDO
    log_trace text,              -- Stack trace completo do ponto de chamada
    session_id varchar(256),
    class_name varchar(256),
    php_sapi varchar(256),       -- 'fpm-fcgi', 'apache2handler', 'cli'
    log_year varchar(4),
    log_month varchar(2),
    log_day varchar(2)
);

-- 2. Log de Comandos SQL Executados pelo Framework
CREATE TABLE system_sql_log (
    id int PRIMARY KEY NOT NULL,
    logdate varchar(20),
    login varchar(256),
    database_name varchar(256),
    sql_command text,
    statement_type varchar(256), -- 'INSERT', 'UPDATE', 'DELETE'
    access_ip varchar(45),
    transaction_id varchar(256),
    log_trace text,
    session_id varchar(256),
    class_name varchar(256),
    php_sapi varchar(256),
    request_id varchar(256),     -- AdiantiCoreApplication::getRequestId()
    log_year varchar(4),
    log_month varchar(2),
    log_day varchar(2)
);

-- 3. Log de Acessos e Sessões de Usuários
CREATE TABLE system_access_log (
    id int PRIMARY KEY NOT NULL,
    sessionid varchar(256),
    login varchar(256),
    login_time varchar(20),
    login_year varchar(4),
    login_month varchar(2),
    login_day varchar(2),
    logout_time varchar(20),
    impersonated char(1),        -- 'Y' ou 'N'
    access_ip varchar(45),
    impersonated_by varchar(200) -- Login do administrador que impersonou
);

-- 4. Log de Requisições HTTP, REST e CLI
CREATE TABLE system_request_log (
    id int PRIMARY KEY NOT NULL,
    endpoint text,
    logdate varchar(256),
    log_year varchar(4),
    log_month varchar(2),
    log_day varchar(2),
    session_id varchar(256),
    login varchar(256),
    access_ip varchar(256),
    class_name varchar(256),
    class_method varchar(256),
    http_host varchar(256),
    server_port varchar(256),
    request_uri text,
    request_method varchar(256), -- 'GET', 'POST', 'CLI', etc.
    query_string text,
    request_headers text,
    request_body text,
    request_duration int         -- Duração em milissegundos (ms)
);

-- 5. Log de Notificações de Acesso (Alerta de Novos IPs / Locais)
CREATE TABLE system_access_notification_log (
    id int PRIMARY KEY NOT NULL,
    login varchar(256),
    email varchar(256),
    ip_address varchar(256),
    login_time varchar(256)
);

-- 6. Log de Agendamentos / Rotinas em Segundo Plano (Schedule)
CREATE TABLE system_schedule_log (
    id int PRIMARY KEY NOT NULL,
    logdate varchar(19),
    title varchar(256),
    class_name varchar(256),
    method varchar(256),
    status varchar(1),           -- 'S' (Sucesso), 'F' (Falha)
    message text
);
```

---

## 3. Índices Recomendados para Otimização em Produção

Com o passar do tempo, tabelas de log crescem consideravelmente. Em bases MySQL ou PostgreSQL, é altamente recomendado criar índices compostos para manter as consultas do painel de administração rápidas:

```sql
-- Índices para system_change_log
CREATE INDEX idx_change_table_pk ON system_change_log (tablename, pkvalue);
CREATE INDEX idx_change_date ON system_change_log (logdate);
CREATE INDEX idx_change_trans ON system_change_log (transaction_id);
CREATE INDEX idx_change_session ON system_change_log (session_id);

-- Índices para system_sql_log
CREATE INDEX idx_sql_date ON system_sql_log (logdate);
CREATE INDEX idx_sql_login ON system_sql_log (login);
CREATE INDEX idx_sql_session ON system_sql_log (session_id);
CREATE INDEX idx_sql_db ON system_sql_log (database_name);

-- Índices para system_request_log
CREATE INDEX idx_request_date ON system_request_log (logdate);
CREATE INDEX idx_request_session ON system_request_log (session_id);
CREATE INDEX idx_request_class ON system_request_log (class_name);

-- Índices para system_access_log
CREATE INDEX idx_access_session ON system_access_log (sessionid);
CREATE INDEX idx_access_login ON system_access_log (login);
```

---

## 4. Estratégia de Rotação e Expurgo de Logs (Housekeeping)

Para evitar esgotamento de disco ou perda de performance em bases com alto volume de transações:

1. **Rotina de Expurgo (Purge Job):**
   - Crie uma classe de rotina em `app/service/` (ou agendada no `SystemSchedule`) para expurgar registros mais antigos que X dias (ex: 90 ou 180 dias):

```php
<?php
class SystemLogPurgeService
{
    public static function purgeOldLogs($days = 90)
    {
        TTransaction::open('log');
        $conn = TTransaction::get();
        
        $limitDate = date('Y-m-d H:i:s', strtotime("-{$days} days"));
        
        $conn->query("DELETE FROM system_sql_log WHERE logdate < '{$limitDate}'");
        $conn->query("DELETE FROM system_request_log WHERE logdate < '{$limitDate}'");
        $conn->query("DELETE FROM system_change_log WHERE logdate < '{$limitDate}'");
        
        TTransaction::close();
    }
}
```

2. **Logs em Arquivo (`TLoggerTXT`):**
   - Para arquivos gerados em `app/output/` ou rotinas batch, utilize o utilitário do sistema operacional (`logrotate` no Linux ou script de limpeza no Windows) para compactar e rotacionar arquivos com mais de 30 dias.
