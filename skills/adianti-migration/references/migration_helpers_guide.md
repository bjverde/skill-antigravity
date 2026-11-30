# Guia de Helpers e Boas Práticas do Subsistema FormDinMigration

Este documento contém os padrões, métodos auxiliares e exemplos práticos para criação de migrations robustas e portáveis no ecossistema **Adianti Framework 8.7+** com o subsistema **FormDin 5**.

---

## 🛠️ Catálogo de Métodos da `FormDinMigration`

A classe `FormDinMigration` (`system/app/lib/widget/FormDin5/migration/FormDinMigration.class.php`) oferece uma suíte completa de helpers agnósticos de SGBD:

| Método | Finalidade | Exemplo de Uso |
| :--- | :--- | :--- |
| **`tableExists(string $table, ?string $db = null): bool`** | Verifica existência de tabela ou view no catálogo do SGBD | `if (!$this->tableExists('produto')) { ... }` |
| **`columnExists(string $table, string $col, ?string $db = null): bool`** | Verifica se coluna existe na tabela | `if (!$this->columnExists('cliente', 'cpf')) { ... }` |
| **`indexExists(string $table, string $idx, ?string $db = null): bool`** | Verifica se índice existe na tabela | `if (!$this->indexExists('venda', 'idx_cliente')) { ... }` |
| **`addColumn(string $table, string $col, string $type, ?string $db = null): void`** | Adiciona coluna com sintaxe compatível para os 6 SGBDs | `$this->addColumn('cliente', 'cpf', 'VARCHAR(14) NULL');` |
| **`dropColumn(string $table, string $col, ?string $db = null): void`** | Remove coluna respeitando particularidades do banco | `$this->dropColumn('cliente', 'cpf_antigo');` |
| **`dropIndex(string $table, string $idx, ?string $db = null): void`** | Remove índice portavelmente | `$this->dropIndex('venda', 'idx_cliente');` |
| **`dropForeignKey(string $table, string $fk, ?string $db = null): void`** | Remove foreign key | `$this->dropForeignKey('pedido', 'fk_pedido_cliente');` |
| **`createOrReplaceView(string $view, string $sql, ?string $db = null): void`** | Cria ou substitui View SQL (`CREATE OR REPLACE` / `CREATE OR ALTER`) | `$this->createOrReplaceView('vw_vendas', 'SELECT ...');` |
| **`dropView(string $view, ?string $db = null): void`** | Remove View com segurança | `$this->dropView('vw_vendas');` |
| **`executeSql(string $sql, array $params = [], ?string $db = null): int`** | Executa comando SQL com prepared statements opcionais | `$this->executeSql("UPDATE produto SET ativo = 'S'");` |
| **`executeByDbms(array $sqlByDbms, ?string $db = null): int`** | Executa SQL diferenciado por driver para sintaxes específicas | `$this->executeByDbms(['mysql' => '...', 'pgsql' => '...']);` |
| **`isMysql()`, `isPostgres()`, `isSqlite()`, `isSqlServer()`** | Verificação booleana do SGBD ativo na conexão da migration | `if ($this->isMysql()) { ... }` |

---

## 📝 Exemplos Práticos no Padrão do Projeto

### Exemplo 1: Migration de Nova Tabela de Negócio com Auditoria

```php
<?php
// system/app/database/migrations/V029CreateContratoTable.php

class V029CreateContratoTable extends FormDinMigration
{
    public function getVersion(): string       { return 'V029'; }
    public function getDescription(): string   { return 'Cria a tabela de contratos com campos de auditoria e status'; }
    public function getDatabase(): string      { return Constantes::DATABASE_GESTAOCD; }
    public function getSystemVersion(): string { return '2.3.4'; }

    public function up(): void
    {
        TTransaction::open(Constantes::DATABASE_GESTAOCD);
        $conn = TTransaction::get();

        echo "    Criando tabela contrato...\n";
        $conn->exec("
            CREATE TABLE IF NOT EXISTS contrato (
                id INT AUTO_INCREMENT PRIMARY KEY,
                cliente_id INT NOT NULL COMMENT 'FK para cliente',
                numero_contrato VARCHAR(50) NOT NULL COMMENT 'Número do contrato',
                valor DECIMAL(15,2) NOT NULL DEFAULT 0.00 COMMENT 'Valor total',
                dt_inicio DATE NOT NULL COMMENT 'Data de início de vigência',
                dt_fim DATE NULL COMMENT 'Data de término',
                status VARCHAR(20) DEFAULT 'ativo' COMMENT 'ativo, cancelado, encerrado',
                system_user_id_include INT NULL COMMENT 'Usuário que incluiu o registro',
                dt_include DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Data de inclusão',
                system_user_id_update INT NULL COMMENT 'Usuário que alterou o registro',
                dt_update DATETIME NULL COMMENT 'Data de alteração',
                system_user_id_del INT NULL COMMENT 'Usuário que excluiu o registro',
                dt_del DATETIME NULL COMMENT 'Data de exclusão (softdelete)',
                CONSTRAINT fk_contrato_cliente FOREIGN KEY (cliente_id) REFERENCES cliente(id) ON DELETE RESTRICT
            ) ENGINE=InnoDB COMMENT 'Tabela de contratos de clientes';
        ");

        echo "    Criando índice em numero_contrato...\n";
        $conn->exec("CREATE INDEX idx_contrato_numero ON contrato (numero_contrato)");

        TTransaction::close();
    }

    public function down(): void
    {
        TTransaction::open(Constantes::DATABASE_GESTAOCD);
        $conn = TTransaction::get();

        echo "    Removendo tabela contrato...\n";
        $conn->exec("DROP TABLE IF EXISTS contrato");

        TTransaction::close();
    }
}
```

---

### Exemplo 2: Migration de Permissão e Menu (`permission`)

Seguindo o padrão de [adianti-permission](../../adianti-permission/SKILL.md) com subqueries seguras para geração de IDs:

```php
<?php
// system/app/database/migrations/V030PermissionsContrato.php

class V030PermissionsContrato extends FormDinMigration
{
    public function getVersion(): string       { return 'V030'; }
    public function getDescription(): string   { return 'Registro dos programas ContratoList e ContratoForm no controle de acesso'; }
    public function getDatabase(): string      { return Constantes::DATABASE_PERMISSION; }
    public function getSystemVersion(): string { return '2.3.4'; }

    public function up(): void
    {
        TTransaction::open(Constantes::DATABASE_PERMISSION);
        $conn = TTransaction::get();

        echo "    Inserindo ContratoList em system_program...\n";
        $conn->exec("
            INSERT INTO system_program (id, name, controller)
            SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM system_program), 'Contratos (Consulta)', 'ContratoList'
            FROM DUAL
            WHERE NOT EXISTS (SELECT 1 FROM system_program WHERE controller = 'ContratoList')
        ");

        echo "    Inserindo ContratoForm em system_program...\n";
        $conn->exec("
            INSERT INTO system_program (id, name, controller)
            SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM system_program), 'Contrato (Cadastro)', 'ContratoForm'
            FROM DUAL
            WHERE NOT EXISTS (SELECT 1 FROM system_program WHERE controller = 'ContratoForm')
        ");

        echo "    Concedendo acesso ao grupo Administrador (ID 1)...\n";
        $conn->exec("
            INSERT INTO system_group_program (id, system_group_id, system_program_id)
            SELECT
                (SELECT COALESCE(MAX(id), 0) + 1 FROM system_group_program),
                1,
                (SELECT id FROM system_program WHERE controller = 'ContratoList')
            FROM DUAL
            WHERE EXISTS (SELECT 1 FROM system_program WHERE controller = 'ContratoList')
              AND NOT EXISTS (
                  SELECT 1 FROM system_group_program
                  WHERE system_group_id = 1
                    AND system_program_id = (SELECT id FROM system_program WHERE controller = 'ContratoList')
              )
        ");

        $conn->exec("
            INSERT INTO system_group_program (id, system_group_id, system_program_id)
            SELECT
                (SELECT COALESCE(MAX(id), 0) + 1 FROM system_group_program),
                1,
                (SELECT id FROM system_program WHERE controller = 'ContratoForm')
            FROM DUAL
            WHERE EXISTS (SELECT 1 FROM system_program WHERE controller = 'ContratoForm')
              AND NOT EXISTS (
                  SELECT 1 FROM system_group_program
                  WHERE system_group_id = 1
                    AND system_program_id = (SELECT id FROM system_program WHERE controller = 'ContratoForm')
              )
        ");

        TTransaction::close();
    }

    public function down(): void
    {
        TTransaction::open(Constantes::DATABASE_PERMISSION);
        $conn = TTransaction::get();

        echo "    Removendo vínculos em system_group_program...\n";
        $conn->exec("
            DELETE FROM system_group_program 
            WHERE system_program_id IN (
                SELECT id FROM system_program WHERE controller IN ('ContratoList', 'ContratoForm')
            )
        ");

        echo "    Removendo programas de system_program...\n";
        $conn->exec("
            DELETE FROM system_program 
            WHERE controller IN ('ContratoList', 'ContratoForm')
        ");

        TTransaction::close();
    }
}
```

---

## ⚡ Comandos CLI do Runner (`run_migrations.php`)

```bash
# Executa todas as migrations pendentes
php run_migrations.php

# Verifica o status atual de cada versão
php run_migrations.php --status

# Reverte a última versão aplicada
php run_migrations.php --rollback

# Reverte as últimas 2 versões
php run_migrations.php --rollback 2

# Reverte até a versão específica
php run_migrations.php --to=V020

# Reseta todas as migrations
php run_migrations.php --reset
```
