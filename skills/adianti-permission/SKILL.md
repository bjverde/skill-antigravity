---
name: adianti-permission
description: >
  Gerencia permissões, programas, grupos, papéis e segurança de acesso no Adianti Framework 8 / Template:
  comandos SQL para system_program, system_group_program, system_user_program, system_role,
  system_user_role e system_program_method_role; restrição de ações/métodos, classes públicas
  (public_classes / public_view), verificação via SystemPermission::checkPermission() e recarga
  de sessão.
  TRIGGER: permissão, system_program, system_group_program, system_user_program, system_role,
  system_program_method_role, SystemPermission, checkPermission, public_classes, public_view,
  Permission denied, liberar tela, restringir botão, permissão por ação, permission.php.
---

# Skill: Permissões e Controle de Acesso (Adianti Framework 8)

> [!NOTE]
> Esta skill cobre o modelo relacional de permissões do Adianti Template (`app/config/permission.php`), os comandos SQL seguros para Migrations (`adianti-migration`), permissões por grupo, usuário e ação/método (`SystemRole`), liberação de telas públicas (`public_classes`) e verificação programática com `SystemPermission::checkPermission()`.

---

## 📐 Modelo Relacional e Arquitetura de Permissões

| Tabela (`permission.php`) | Finalidade | Observação |
| :--- | :--- | :--- |
| `system_program` | Cadastro de classes/telas (`controller`) | Toda página autenticada precisa de registro aqui. |
| `system_group` | Grupos de usuários (ex.: `1` = Admin, `2` = Standard) | Preferencial para concessão coletiva de acessos. |
| `system_group_program` | Vínculo Grupo ↔ Programa | Libera o programa para todos os usuários do grupo. |
| `system_user_program` | Vínculo Usuário ↔ Programa | Libera programa pontual diretamente para um usuário específico. |
| `system_role` | Papéis de usuário (perfis de ação) | Usado para restringir métodos/botões específicos. |
| `system_user_role` | Vínculo Usuário ↔ Papel | Atribui papéis a cada usuário. |
| `system_program_method_role` | Vínculo Programa + Método ↔ Papel | Define quais papéis podem executar um método restrito (`method_name`). |
| `system_unit` / `system_user_unit` | Unidades organizacionais e vínculo com usuário | Alimenta `userunitid` no login quando `multiunit` está ativo. |

> [!CAUTION]
> **Nunca remova `app/config/permission.php`:** mesmo que as tabelas de permissão fiquem no mesmo banco da aplicação, mantenha `permission.php` configurado apontando para esse banco — o Template e as migrations de permissão abrem transações explicitamente com `TTransaction::open('permission')`.

---

## 📌 Parâmetros dos Templates SQL

| Variável | Descrição | Exemplo |
| :--- | :--- | :--- |
| `<NomeAmigável>` | Nome legível exibido no cadastro e no Menu | `"Cadastro de Produtos"` |
| `<NomeClasse>` | Nome **EXATO** da classe Controller (`Case Sensitive`) | `"ProdutoForm"` |
| `<ID_GRUPO>` | ID do grupo em `system_group` (`1` = Administrador) | `1` ou `2` |
| `<ID_USUARIO>` | ID do usuário em `system_user` | `5` |
| `<ID_ROLE>` | ID do papel em `system_role` | `3` |
| `<NomeMetodo>` | Nome exato do método PHP a restringir (ex.: botão/ação) | `"onDelete"` |

---

## 🛠️ Blocos de Comandos SQL Seguros (Migrations)

> [!IMPORTANT]
> **IDs Sequenciais sem Colisão:** nunca use IDs fixos (`VALUES (151, ...)`). Em tabelas sem `AUTO_INCREMENT`, use `COALESCE(MAX(id), 0) + 1` encapsulado em subquery derivada `(SELECT ... ) AS tmp` (compatível com **MySQL**, **PostgreSQL** e **SQLite**, evitando erro de tabela-alvo no `FROM` do MySQL e `NULL` em tabela vazia).

### 1. Inserir Programa (`system_program`) com Proteção contra Duplicidade
```sql
INSERT INTO system_program (id, name, controller)
SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM (SELECT id FROM system_program) AS tmp),
       '<NomeAmigável>',
       '<NomeClasse>'
WHERE NOT EXISTS (
    SELECT 1 FROM system_program WHERE controller = '<NomeClasse>'
);
```

### 2. Vincular ao Grupo (`system_group_program`)
```sql
INSERT INTO system_group_program (id, system_group_id, system_program_id)
SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM (SELECT id FROM system_group_program) AS tmp),
       <ID_GRUPO>,
       p.id
FROM system_program p
WHERE p.controller = '<NomeClasse>'
  AND NOT EXISTS (
      SELECT 1
      FROM system_group_program gp
      WHERE gp.system_group_id = <ID_GRUPO>
        AND gp.system_program_id = p.id
  );
```

### 3. Vincular Diretamente a um Usuário (`system_user_program`)
Use apenas para exceções pontuais (para acessos coletivos, prefira `system_group_program`):
```sql
INSERT INTO system_user_program (id, system_user_id, system_program_id)
SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM (SELECT id FROM system_user_program) AS tmp),
       <ID_USUARIO>,
       p.id
FROM system_program p
WHERE p.controller = '<NomeClasse>'
  AND NOT EXISTS (
      SELECT 1
      FROM system_user_program up
      WHERE up.system_user_id = <ID_USUARIO>
        AND up.system_program_id = p.id
  );
```

### 4. Permissões por Ação / Métodos Restritos (`SystemRole`)
Por padrão no Template, quem tem acesso à página pode acionar todos os botões. Para restringir métodos específicos (ex.: `onDelete`, `onAprovar`) apenas a determinados papéis (`system_role`), o `engine.php` valida via `AdiantiCoreApplication::setActionVerification(['SystemPermission', 'checkPermission'])`:

```sql
-- 1) Criar papel (se ainda não existir)
INSERT INTO system_role (id, name)
SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM (SELECT id FROM system_role) AS tmp),
       '<NomePapel>'
WHERE NOT EXISTS (SELECT 1 FROM system_role WHERE name = '<NomePapel>');

-- 2) Vincular usuário ao papel (system_user_role)
INSERT INTO system_user_role (id, system_user_id, system_role_id)
SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM (SELECT id FROM system_user_role) AS tmp),
       <ID_USUARIO>,
       <ID_ROLE>
WHERE NOT EXISTS (
    SELECT 1 FROM system_user_role WHERE system_user_id = <ID_USUARIO> AND system_role_id = <ID_ROLE>
);

-- 3) Restringir método do programa para o papel (system_program_method_role)
INSERT INTO system_program_method_role (id, system_program_id, system_role_id, method_name)
SELECT (SELECT COALESCE(MAX(id), 0) + 1 FROM (SELECT id FROM system_program_method_role) AS tmp),
       p.id,
       <ID_ROLE>,
       '<NomeMetodo>'
FROM system_program p
WHERE p.controller = '<NomeClasse>'
  AND NOT EXISTS (
      SELECT 1
      FROM system_program_method_role pmr
      WHERE pmr.system_program_id = p.id
        AND pmr.system_role_id = <ID_ROLE>
        AND pmr.method_name = '<NomeMetodo>'
  );
```

### 5. Remover Registro Completo (Rollback / `down()`)
Sempre remova primeiro **todas** as tabelas dependentes (`system_program_method_role`, `system_user_program`, `system_group_program`) antes de excluir de `system_program`, evitando falhas de chave estrangeira:

```sql
DELETE FROM system_program_method_role
WHERE system_program_id IN (SELECT id FROM system_program WHERE controller = '<NomeClasse>');

DELETE FROM system_user_program
WHERE system_program_id IN (SELECT id FROM system_program WHERE controller = '<NomeClasse>');

DELETE FROM system_group_program
WHERE system_program_id IN (SELECT id FROM system_program WHERE controller = '<NomeClasse>');

DELETE FROM system_program
WHERE controller = '<NomeClasse>';
```

### Alternativa via ORM (`TRecord`) dentro de Migrations PHP
Quando preferir manipular via código PHP em vez de SQL bruto (aproveitando `IDPOLICY` da Model):

```php
TTransaction::open('permission');
$program = SystemProgram::where('controller', '=', '<NomeClasse>')->first();
if (!$program) {
    $program = new SystemProgram;
    $program->name       = '<NomeAmigável>';
    $program->controller = '<NomeClasse>';
    $program->store();
}
$program->addSystemGroup(new SystemGroup(1));
TTransaction::close();
```

---

## 🌐 Classes Públicas e Verificação Programática

### 1. Liberar Telas Públicas (Sem Login — `app/config/application.php`)
Telas públicas (como `LoginForm` ou páginas institucionais) não dependem de `system_program`, mas devem ser declaradas em `public_classes`. Para exibir um menu público antes do login, ative `public_view` e configure `menu-public.xml` (ver [adianti-menuxml](../adianti-menuxml/SKILL.md)):

```php
// app/config/application.php
return [
    'general' => [
        // ...
        'public_view'  => '1',
        'public_entry' => 'PublicView',
    ],
    'permission' => [
        'public_classes' => [
            'PublicView',
        ],
    ],
];
```

> [!TIP]
> Além das `public_classes`, o `engine.php` também permite que todo usuário autenticado acesse programas padrão listados em `TApplication::hasDefaultPermissions($class)` (ex.: perfil, preferências, notificações).

### 2. Verificar Permissão em Código PHP (`SystemPermission::checkPermission`)
As permissões do usuário são carregadas na sessão no momento do login em `TSession::getValue('programs')` e `TSession::getValue('methods')`:

```php
// Verifica acesso à tela inteira
if (SystemPermission::checkPermission('ProdutoForm')) {
    // usuário tem permissão no programa (ou classe é pública)
}

// Verifica acesso à tela + método específico (considera system_program_method_role)
if (SystemPermission::checkPermission('ProdutoList', 'onDelete')) {
    // usuário pode executar a ação
}
```

### 🔍 Queries Úteis de Diagnóstico
```sql
SELECT id, name FROM system_group ORDER BY id;
SELECT id, name FROM system_role ORDER BY id;
SELECT id, name, controller FROM system_program WHERE controller = '<NomeClasse>';
```

---

## ✅ Checklist de Validação (Obrigatório)

- [ ] O nome da classe (`controller`) existe em `app/control/` com grafia exata (`Case Sensitive`)?
- [ ] A Migration ([adianti-migration](../adianti-migration/SKILL.md)) abre a transação no banco `'permission'` (mantendo `app/config/permission.php` intacto)?
- [ ] Os inserts usam `COALESCE(MAX(id), 0) + 1` com subquery derivada e `WHERE NOT EXISTS` (sem IDs fixos)?
- [ ] O rollback (`down()`) remove dependências em `system_program_method_role`, `system_user_program` e `system_group_program` antes de `system_program`?
- [ ] Foi confirmado o `<ID_GRUPO>` correto (ou configurada restrição por método em `system_program_method_role` / `public_classes` se aplicável)?
- [ ] Após rodar a migration, o usuário executou **Recarregar permissões** (avatar do usuário) ou **logout/login** para atualizar a sessão (`programs` / `methods`)?

---
*Este repositório é mantido pela [**Adianti Skill Factory**](../adianti-skill-factory/SKILL.md).*
