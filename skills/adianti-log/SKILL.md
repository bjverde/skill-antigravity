---
name: Adianti Logging & Auditing
description: Guia completo para auditoria, rastreamento e geração de logs no Adianti Framework 8.7+ (SystemChangeLogTrait, SystemSqlLogService, SystemRequestLogService, SystemAccessLogService, TLogger, TLoggerTXT/STD/HTML, log.php, application.ini/php, dashboards e telas de monitoramento). TRIGGER: log, logging, auditoria, audit, SystemChangeLog, SystemChangeLogTrait, SystemSqlLog, SystemSqlLogService, SystemRequestLog, SystemRequestLogService, SystemAccessLog, SystemAccessLogService, SystemScheduleLog, TLogger, TLoggerTXT, TLoggerSTD, TLoggerHTML, setLogger, setLoggerFunction, TTransaction::log, dump, slog, request_log, log.php, system_change_log, system_sql_log, system_request_log, system_access_log.
---

# 📝 Adianti Logging & Auditing

> [!NOTE]
> **Atualizado e projetado para o Adianti Framework 8.7 em diante.**
> Este guia cobre de ponta a ponta todos os mecanismos de log e auditoria disponíveis no ecossistema Adianti Framework e Adianti Template: auditoria de dados em Models (`TRecord`), log global de instruções SQL em bancos de dados, log detalhado de requisições HTTP/REST/CLI, rastreamento de acessos e impersonações de usuários, agendamentos, além de geração de logs manuais em arquivos texto e depuração em desenvolvimento.

---

## 📚 Referências Sob Demanda (`references/`)

| Quando consultar | Arquivo de Referência |
| :--- | :--- |
| DDL oficial das tabelas de log (`log.sql`), schemas, índices recomendados para produção (MySQL/PostgreSQL) e rotinas de expurgo/rotação (*housekeeping*) | [log_schema_config.md](./references/log_schema_config.md) |

---

## 🏗️ 1. Arquitetura de Logs no Adianti Framework

O Adianti Framework divide as responsabilidades de log em **5 pilares complementares**, garantindo isolamento de desempenho e conformidade com auditorias de segurança e LGPD:

| Pilar | Classe / Trait Principal | Tabela no Banco `log` | Onde se Habilita | O que Registra |
| :--- | :--- | :--- | :--- | :--- |
| **1. Auditoria de Dados** | `SystemChangeLogTrait` / `SystemChangeLogService` | `system_change_log` | Declarativa na Model (`use SystemChangeLogTrait;`) | `created`, `changed`, `deleted`, valor antigo vs. novo por coluna, usuário, IP, sessão e transação |
| **2. Log de Comandos SQL** | `SystemSqlLogService` (`AdiantiLoggerInterface`) | `system_sql_log` | Configuração da base (`'slog' => 'SystemSqlLogService'`) | Comandos `INSERT`, `UPDATE`, `DELETE` gerados pelo framework, tempo, banco, stack trace e request ID |
| **3. Log de Requisições** | `SystemRequestLogService` | `system_request_log` | `app/config/application.php` (`request_log = '1'`) | URI, classe/método, duração (ms), headers, IP, usuário e payload (senhas ofuscadas automaticamente) |
| **4. Log de Acessos** | `SystemAccessLogService` | `system_access_log` | Automático no Template (`LoginForm`) | Login, logout, IP, tempo de sessão, flag de impersonação (`impersonated`) e administrador que impersonou |
| **5. Arquivos & Debug** | `TLogger` / `TLoggerTXT` / `TTransaction::log` | Arquivo em disco (ex: `app/output/*.txt`) ou tela | Programático na transação ou rotina batch | Mensagens livres de log, monitoramento de scripts CLI/CRON e dumps de depuração de queries |

```mermaid
flowchart TD
    subgraph App["Aplicação (TPage / REST / CLI / Model)"]
        AR["Model (TRecord)"] -->|"use SystemChangeLogTrait"| CLS["SystemChangeLogService"]
        TX["TTransaction / PDO"] -->|"'slog' => 'SystemSqlLogService'"| SLS["SystemSqlLogService"]
        REQ["AdiantiCoreApplication / REST"] -->|"'request_log' => '1'"| RLS["SystemRequestLogService"]
        LOGIN["LoginForm"] -->|"onLogin / onLogout"| ALS["SystemAccessLogService"]
        BATCH["Rotinas / Scripts Batch"] -->|"TLoggerTXT / dump"| TXT["Arquivos de Log (.txt)"]
    end

    subgraph LogDB["Banco Isolado de Logs (app/config/log.php)"]
        CLS --> TBL_CHANGE["system_change_log"]
        SLS --> TBL_SQL["system_sql_log"]
        RLS --> TBL_REQ["system_request_log"]
        ALS --> TBL_ACCESS["system_access_log"]
    end
```

---

## 🗄️ 2. Banco de Dados de Log Dedicado (`app/config/log.php`)

Por padrão de arquitetura, todos os logs transacionais do sistema são gravados na conexão dedicada nomeada `'log'`. Isso previne que a gravação intensa de logs bloqueie tabelas de negócio da aplicação.

```php
// app/config/log.php
<?php
return [
    'host'  => "127.0.0.1",
    'port'  => "3306",
    'name'  => "gestaocd_log",
    'user'  => "usr_gestaocd",
    'pass'  => "senha_segura",
    'type'  => "mysql",
    'prep'  => "1",
    'char'  => "utf8mb4"
];
```

> [!IMPORTANT]
> **Nunca remova a conexão `log.php`**. Todos os serviços de log (`System*LogService`) contam com verificação automática: se a transação corrente for diferente da base `'log'`, eles abrem `TTransaction::open('log')`, persistem o registro de log e fecham a transação de log de forma transparente.

---

## 🛡️ 3. Auditoria de Dados em Models (`SystemChangeLogTrait`)

Para auditar alterações detalhadas campo a campo em qualquer tabela do sistema, basta incluir a trait `SystemChangeLogTrait` na Model correspondente.

### 3.1. Como habilitar na Model

```php
<?php
// app/model/cadastros/Cliente.php
class Cliente extends TRecord
{
    const TABLENAME  = 'cliente';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'serial';

    // Ativa a auditoria de alterações automáticas para este modelo
    use SystemChangeLogTrait;

    // Campos automáticos de timestamps e usuários
    const CREATEDBY = 'created_by';
    const CREATEDAT = 'created_at';
    const UPDATEDBY = 'updated_by';
    const UPDATEDAT = 'updated_at';
    const DELETEDBY = 'deleted_by';
    const DELETEDAT = 'deleted_at'; // Habilita Soft Delete
    
    // ... restante da model
}
```

### 3.2. Ciclo de Vida do Rastreamento

A trait `SystemChangeLogTrait` intercepta automaticamente os hooks do ciclo de persistência do `TRecord`:
1. **`onBeforeStore($object)`**: Antes de persistir, carrega o estado atual do banco (`parent::load()`) e armazena em `$this->lastState`.
2. **`onAfterStore($object)`**: Compara `$this->lastState` com os atributos recebidos. Se for um novo registro, grava operação `'created'`. Se for alteração, identifica exatamente quais colunas mudaram e grava um registro para cada coluna com `'operation' => 'changed'`, armazenando `$oldvalue` e `$newvalue`.
3. **`onAfterDelete($object)`**: 
   - Se a model possuir Soft Delete (`DELETEDAT`), grava a operação como alteração contendo a data do soft delete.
   - Se for exclusão física, grava cada coluna do objeto com `'operation' => 'deleted'`.

> [!TIP]
> Colunas automáticas como `created_at`, `updated_at`, `deleted_at`, `created_by` e `updated_by` são ignoradas no detalhamento de colunas modificadas para manter o log limpo e focado nos campos de negócio.

---

## ⚡ 4. Log Global de Comandos SQL (`SystemSqlLogService`)

O Adianti permite registrar todas as instruções SQL executadas no banco de dados. Isso é configurado individualmente para cada base desejada.

### 4.1. Como Ativar na Conexão do Banco

No arquivo de configuração da base (ex: `app/config/erpcertificadodigital.php`), adicione a chave `'slog'`:

```php
// app/config/erpcertificadodigital.php
<?php
return [
    'host'  => "127.0.0.1",
    'port'  => "3306",
    'name'  => "gestaocd",
    'user'  => "root",
    'pass'  => "",
    'type'  => "mysql",
    'prep'  => "1",
    'char'  => "utf8mb4",
    'zone'  => "America/Sao_Paulo",
    'slog'  => "SystemSqlLogService" // Ativa o log global de SQL nesta base
];
```

### 4.2. Funcionamento do Logger de SQL

1. A classe `SystemSqlLogService` implementa `AdiantiLoggerInterface` com o método `write($message)`.
2. Ela intercepta apenas comandos modificadores (`INSERT`, `UPDATE`, `DELETE`), evitando poluição de comandos `SELECT`.
3. Possui proteção automática contra recursão (`avoid log of log`): se o banco sendo manipulado for a própria conexão `'log'`, ela não gera log.
4. Grava em `system_sql_log`: data/hora, login, nome da base, comando SQL, tipo de instrução, IP, ID único da transação, rastreamento completo da pilha (*stack trace* com arquivos e linhas), classe em execução e `request_id`.

---

## 🌐 5. Log de Requisições HTTP, REST e CLI (`SystemRequestLogService`)

O log de requisições monitora a entrada de dados no sistema: chamadas de tela, execuções via linha de comando (`cmd.php`) e requisições REST/RESTful da API.

### 5.1. Como Ativar no `application.php`

Edite o arquivo `app/config/application.php`:

```php
// app/config/application.php
return [
    'general' => [
        'timezone'            => 'America/Sao_Paulo',
        'language'            => 'pt',
        'application'         => 'gestorcd',
        'theme'               => 'adminbs5',
        'request_log_service' => 'SystemRequestLogService',
        'request_log'         => '1',                // '1' ativa o log de requisições
        'request_log_types'   => 'cli,web,rest',      // Tipos monitorados
    ]
];
```

### 5.2. Segurança e Ofuscação Automática de Dados Sensíveis

O `SystemRequestLogService` protege dados sigilosos por padrão. Parâmetros como senhas e tokens são automaticamente ofuscados com `'*****'` antes de gravar no banco:
- Chaves protegidas: `password`, `repassword`, `confirm_password`, `token`, `auth_token`, `password1`, `password2`.
- Além disso, mede com precisão o tempo gasto na requisição (`request_duration` em milissegundos), permitindo identificar rotas lentas ou gargalos na API.

---

## 🔑 6. Log de Acessos e Sessões (`SystemAccessLogService`)

O módulo de controle de acesso registra automaticamente cada entrada e saída do usuário:

```php
// Chamado no login (LoginForm):
SystemAccessLogService::registerLogin();

// Chamado no login com impersonação (quando um admin assume a sessão de outro usuário):
SystemAccessLogService::registerLogin(true, $adminLogin);

// Chamado no logout ou expiração de sessão:
SystemAccessLogService::registerLogout();
```

- **Tabela `system_access_log`**: armazena `sessionid`, `login`, `login_time`, `logout_time`, `access_ip`, flag `impersonated` ('Y'/'N') e `impersonated_by`.
- **Notificação de novos acessos**: O serviço `SystemAccessNotificationLogService::register($login, $email, $ip)` pode ser acionado para alertar o usuário quando houver login a partir de um IP inédito.

---

## 📄 7. Logs em Arquivo TXT, Saída Padrão e Depuração (`TLogger`)

Para rotinas batch, tarefas cron, integrações com APIs externas ou depuração pontual durante o desenvolvimento, utilize a família `TLogger`:

### 7.1. Drivers Nativos do Framework (`Adianti\Log`)

| Driver | Classe | Destino | Uso Recomendado |
| :--- | :--- | :--- | :--- |
| **Arquivo TXT** | `TLoggerTXT` | Arquivo em disco (ex: `app/output/job.log`) | Rotinas CRON, integrações em segundo plano e batch jobs |
| **Saída Padrão** | `TLoggerSTD` | Console / Terminal / stdout | Execuções via CLI (`php cmd.php`) e depuração imediata |
| **HTML** | `TLoggerHTML` | Arquivo HTML formatado | Relatórios de execução e documentação de transações |
| **XML** | `TLoggerXML` | Arquivo estruturado em XML | Integração com analisadores de log legados |

### 7.2. Definindo o Logger na Transação

```php
use Adianti\Database\TTransaction;
use Adianti\Log\TLoggerTXT;

try
{
    TTransaction::open('gestaocd');
    
    // Direciona todos os SQLs gerados nesta transação para um arquivo texto
    TTransaction::setLogger(new TLoggerTXT('app/output/transacao_importacao.log'));
    
    // Escreve comentários manuais personalizados no log
    TTransaction::log("** INÍCIO DO PROCESSAMENTO EM LOTE **");
    
    $cliente = new Cliente;
    $cliente->nome = 'Empresa Teste';
    $cliente->store();
    
    TTransaction::log("** CLIENTE SALVO COM SUCESSO ID: {$cliente->id} **");
    
    TTransaction::close();
}
catch (Exception $e)
{
    TTransaction::rollback();
    new TMessage('error', $e->getMessage());
}
```

### 7.3. Depuração Rápida com `setLoggerFunction` ou `dump`

Em fase de testes e desenvolvimento, para inspecionar queries sem abrir arquivos em disco:

```php
// Opção A: Exibir os comandos SQL diretamente na tela via echo
TTransaction::open('gestaocd');
TTransaction::setLoggerFunction(function($sql) {
    echo "<pre style='color:blue'>[SQL]: {$sql}</pre>";
});

// Opção B: Dump instantâneo na tela (ou passe caminho de arquivo como parâmetro)
TTransaction::open('gestaocd');
TTransaction::dump(); // Executa dump dos comandos direto na tela
```

---

## 🖥️ 8. Telas e Painéis Administrativos no Template

O Adianti Template já fornece um conjunto completo de telas nativas para consulta aos logs, disponíveis no menu **Administração > Logs**:

| Tela / Controller | Rota / Action | Finalidade |
| :--- | :--- | :--- |
| **SystemAccessLogList** | `class=SystemAccessLogList` | Consulta de logins/logouts de usuários com filtros por data, login e IP |
| **SystemChangeLogView** | `class=SystemChangeLogView` | Histórico detalhado de alterações de registros com valores antigos vs. novos |
| **SystemSqlLogList** | `class=SystemSqlLogList` | Comandos SQL disparados por programa, usuário e banco |
| **SystemRequestLogList** | `class=SystemRequestLogList` | Requisições HTTP/REST/CLI com status, duração e parâmetros |
| **SystemScheduleLogList** | `class=SystemScheduleLogList` | Histórico de execução de tarefas agendadas em segundo plano |
| **SystemLogDashboard** | `class=SystemLogDashboard` | Painel gerencial gráfico com volume de acessos, erros e requisições |
| **SystemPHPErrorLogView** | `class=SystemPHPErrorLogView` | Visualizador seguro do log de erros PHP (`error_log`) do servidor |

### 8.1. Rastreamento Cruzado entre Telas

Uma das principais vantagens da arquitetura de logs do Adianti é o **rastreamento correlacionado**:
- Na tela de **Logs de Acesso** (`SystemAccessLogList`), cada linha de login de usuário possui ações de navegação direta para:
  - **Ver Logs de SQL da Sessão**: abre `SystemSqlLogList` filtrando exatamente pelo `session_id`.
  - **Ver Logs de Mudança da Sessão**: abre `SystemChangeLogView` filtrando pelo `session_id`.
  - **Ver Requisições da Sessão**: abre `SystemRequestLogList` com o histórico daquela navegação.

---

## 🏁 Checklist de Implementação e Boas Práticas

- [ ] **Banco isolado verificado**: Certifique-se de que o arquivo `app/config/log.php` existe e possui conectividade com o banco de logs.
- [ ] **Auditoria de modelos críticos**: Adicione `use SystemChangeLogTrait;` em todas as models sensíveis de negócio (pedidos, certificados, contratos, usuários).
- [ ] **Log de SQL ligado apenas onde necessário**: Ative `'slog' => 'SystemSqlLogService'` nas bases principais de produção, mantendo desligado em bases de integração somente leitura de alta frequência se não houver exigência de auditoria.
- [ ] **Requisições REST e Web seguras**: Habilite `request_log = '1'` em `app/config/application.php` para auditoria de chamadas de API, garantindo que chaves sigilosas permaneçam mascaradas.
- [ ] **Expurgo e manutenção programada**: Em sistemas com alto volume, configure rotina de limpeza periódica (expurgo com 90 ou 180 dias) conforme documentado em [log_schema_config.md](./references/log_schema_config.md).
