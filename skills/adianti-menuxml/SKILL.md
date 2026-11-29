---
name: adianti-menuxml
description: >
  Inclui novas entradas no arquivo system/menu.xml do Adianti Framework.
  Verifica se a tela já possui permissões registradas antes de adicionar ao menu.
---

# Skill: Gerador de Menu (Adianti Framework)

> [!NOTE]
> Esta skill é responsável por adicionar novas opções de navegação no arquivo central de interface `system/menu.xml`, garantindo que a classe já possua permissões registradas antes da inclusão.

## 🛠️ Procedimento Interno para o Agente (IA)

Sempre que o usuário pedir para "adicionar ao menu":

### 1. Validação de Pré-Requisitos
Antes de editar o XML, verifique:
- Se a classe (Controller) existe.
- Se existe uma **Migration** de permissão para esta classe (conforme `adianti-migration`).
- Se não houver, avise ao usuário: *"Essa tela ainda não tem permissões no banco. Gostaria de criar a migration primeiro?"*.

### 2. Formatação do XML
O item deve ser inserido dentro do nó `<menu>` ou de um `<menugroup>` existente.

**Template de Item**:
```xml
<menuitem label="<Nome Amigável>">
    <icon>fas:chevron-right</icon>
    <action><NomeDaClasse></action>
</menuitem>
```

---

## 📐 Padrões de Interface
| Elemento | Regra | Exemplo |
| :--- | :--- | :--- |
| `label` | Use o nome amigável (Pascal Case com espaços). | "Lista de Preços" |
| `icon` | Sempre use o prefixo `fas:` (FontAwesome Solid). | `fas:barcode` |
| `action` | O nome EXATO da classe Controller. | `PrecoList` |

> [!TIP]
> **Hierarquia**: Se o usuário não especificar o grupo, procure por um grupo relacionado (ex: "Cadastros", "Relatórios") ou adicione na raiz do menu.

---

## 🏁 Checklist de Conclusão

- [ ] A classe Controller referenciada em `<action>` existe em `app/control/`?
- [ ] A permissão de acesso já foi registrada (ou o usuário foi avisado para criar a migration via [adianti-migration](../adianti-migration/SKILL.md))?
- [ ] O `label` está em Pascal Case, o `icon` usa prefixo `fas:` e o XML permanece bem formado?

---
*Skill ativada por: "adicionar ao menu", "editar menu.xml", "nova entrada no menu".*
