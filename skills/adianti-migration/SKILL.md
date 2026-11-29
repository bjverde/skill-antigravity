---
name: adianti-migration
description: >
  Automatiza a criação de arquivos de Migration PHP para o Adianti Framework.
  Gera a classe V00x... e o template up/down para qualquer mudança de banco.
---

# Skill: Gerador de Migrations (Adianti Framework)

> [!NOTE]
> Esta skill é o motor para criar os arquivos de versionamento do banco de dados localizados em `system/app/database/migrations/`, gerando a classe `VXXX...` com os métodos `up()` e `down()`.

## 📐 Padrões Técnicos

| Regra | Detalhamento |
| :--- | :--- |
| **Diretório** | `system/app/database/migrations/` |
| **Nomenclatura** | `V<PROXIMO_NUMERO><NomeDaAcao>.php` (classe PHP idêntica ao nome do arquivo sem `.php`) |
| **Banco de Permissões** | Usar banco `'permission'` e consultar [adianti-permission](../adianti-permission/SKILL.md) para queries de `up()`/`down()` |
| **Banco Principal** | Para novas tabelas/alterações de negócio, usar o banco principal definido em [adianti_persistence](../adianti_persistence/SKILL.md) |

## 🛠️ Procedimento Interno para o Agente (IA)

Sempre que o usuário pedir para "criar uma migration":

### 1. Determinar Versão
- Liste os arquivos na pasta `system/app/database/migrations/`.
- Identifique o maior número `VXXX` (ex: `V015`).
- Defina o próximo número (ex: `V016`).

### 2. Gerar Arquivo
O arquivo deve ser nomeado `V<Versao><Assunto>.php`.

**Template Geral**:
```php
<?php

class V<PROXIMO_NUMERO><NomeDaAcao> extends Migration
{
    public function getVersion(): string { return 'V<PROXIMO_NUMERO>'; }

    public function getDescription(): string 
    { 
        return '<Descricao Amigável da Mudança>'; 
    }

    public function up(): void 
    {
        TTransaction::open('<DATABASE_NAME>');
        $conn = TTransaction::get();
        
        // Comandos SQL aqui
        $conn->exec("...");
        
        TTransaction::close();
    }

    public function down(): void 
    {
        TTransaction::open('<DATABASE_NAME>');
        $conn = TTransaction::get();
        
        // Rollback SQL aqui
        $conn->exec("...");
        
        TTransaction::close();
    }
}
```

---

## 📐 Padrões de Uso
1. **Banco Permission**: Se a migration for de permissões, consulte a skill `adianti-permission` para preencher os comandos SQL nos métodos `up()` e `down()`.
2. **Banco de Dados**: Se não for especificado, o default para novas tabelas é o banco principal definido na skill `adianti_persistence`.

> [!IMPORTANT]
> **Consistência**: O nome da classe PHP **deve** ser idêntico ao nome do arquivo (sem o `.php`).

---

## 🏁 Checklist de Conclusão

- [ ] A versão `VXXX` foi calculada a partir da maior versão existente em `system/app/database/migrations/`?
- [ ] O nome da classe PHP coincide exatamente com o nome do arquivo e o retorno de `getVersion()`?
- [ ] Ambos os métodos `up()` e `down()` abrem e fecham `TTransaction` no banco correto?
- [ ] Em migrations de permissão, foram seguidas as subqueries `MAX(id) + 1` da skill [adianti-permission](../adianti-permission/SKILL.md)?

---
*Skill ativada por: "criar migration", "nova versão de banco", "migration SQL".*
