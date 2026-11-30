---
name: adianti-form-field-style
description: >
  Padroniza o estilo de código na criação de campos de formulário no Adianti Framework.
  Define dois padrões de organização: FormDin (Padrão/Default com TFormDinLabelField) e Adianti (Sob demanda).
  TRIGGER: estilo de código, padrão FormDin, padrão Adianti, TFormDinLabelField, getObjTLabel,
  form field style, organização de campos, declarar campos.
---

# Skill: Estilo de Código para Campos de Formulário (Adianti)

> [!NOTE]
> Esta skill define o padrão de escrita e organização de código para a instanciação e configuração de campos de formulários (`TEntry`, `TCombo`, `TDate`, etc.) em classes `Form.php`, filtros de `List.php`, telas Mestre-Detalhe ([adianti-master-detail](../adianti-master-detail/SKILL.md)) e telas migradas do FormDin. Para o catálogo completo de componentes, máscaras, validações e ciclo CRUD, consulte [adianti-form](../adianti-form/SKILL.md).

## 📐 Padrões Aceitos

| Padrão | Quando Usar | Organização do Código | Rótulos (Labels) |
| :--- | :--- | :--- | :--- |
| **FormDin (Default)** | Sempre que o usuário não especificar outro padrão | Todas as configurações agrupadas imediatamente abaixo da instanciação de cada campo | `TFormDinLabelField::getObjTLabel("Label", $obrigatorio)` |
| **Adianti (Sob Demanda)** | Apenas quando o usuário solicitar explicitamente | Todas as instanciações primeiro, seguidas por blocos agrupados por tipo de configuração | `new TLabel("Label", ...)` |

> [!IMPORTANT]
> Se o usuário não especificar qual padrão utilizar, **utilize sempre o Padrão FormDin**.

---

## 1. Padrão FormDin (🏆 PADRÃO / DEFAULT)

Se o usuário não especificar qual padrão utilizar, **utilize sempre o Padrão FormDin**.

Neste padrão, todas as chamadas de métodos que configuram um campo **devem ficar imediatamente abaixo de sua instanciação**. Cada campo deve ser um bloco lógico contínuo. Separe blocos de campos diferentes com uma linha em branco.

### ✅ O que FAZER no Padrão FormDin
Configure tudo relacionado ao objeto imediatamente após sua criação.

```php
$nome = new TEntry('nome');
$nome->addValidation("Nome", new TRequiredValidator());
$nome->setMaxLength(255);
$nome->setSize('100%');

$cpf = new TEntry('cpf');
$cpf->addValidation("Documento", new TRequiredValidator());
$cpf->setInnerIcon(new TImage('fas:smile #4CAF50'), 'right');
$cpf->setMask('999.999.999-99');
$cpf->setMaxLength(20);
$cpf->setSize('calc(100% - 140px)');
```

### 🔧 Ordem Sugerida de Configurações (FormDin)
Para manter a consistência, ao configurar um campo, siga preferencialmente a ordem abaixo:
1. Instanciação (`new TEntry(...)`, `new TCombo(...)`)
2. Adição de Itens (para `TCombo`, `TRadioGroup`, etc. usando `addItems`)
3. Validações (`addValidation`)
4. Ícones (`setInnerIcon`)
5. Máscaras e Formatações (`setMask`, `setNumericMask`, `setDatabaseMask`)
6. Limites de Caracteres (`setMaxLength`)
7. Tamanho do Componente (`setSize`)
8. Eventos e Ações (`setChangeAction`, `setExitAction`, `enableSearch`, `setEditable`)

### 🏷️ Rótulos (Labels) no Padrão FormDin
Ao adicionar os campos ao formulário (ex: `$this->form->addFields(...)`), utilize a classe `TFormDinLabelField::getObjTLabel` em vez de `new TLabel`.
O segundo parâmetro indica se o campo é obrigatório (`true`) ou opcional (`false`).

```php
// Correto no padrão FormDin
$row = $this->form->addFields([TFormDinLabelField::getObjTLabel("Nome", true), $nome]);
```

---

## 2. Padrão Adianti (⚠️ APENAS SOB DEMANDA EXPLÍCITA)

Este padrão só deve ser utilizado **se o usuário solicitar explicitamente** ("Crie no padrão Adianti", por exemplo).

Neste formato, a instanciação de todos os campos ocorre primeiro. Em seguida, os métodos de configuração são agrupados por tipo de configuração (todas as validações juntas, todos os max lengths juntos, todos os tamanhos juntos, etc).

### ✅ O que FAZER no Padrão Adianti
Agrupe as operações por tipo de configuração:

```php
        $id = new TEntry('id');
        $nome = new TEntry('nome');
        $sigla = new TEntry('sigla');
        $codigo_ibge = new TEntry('codigo_ibge');

        $nome->addValidation("Nome", new TRequiredValidator());
        $sigla->addValidation("Sigla", new TRequiredValidator());
        $codigo_ibge->addValidation("Código IBGE", new TRequiredValidator());

        $id->setEditable(false);
        $sigla->setMaxLength(2);
        $nome->setMaxLength(255);
        $codigo_ibge->setMaxLength(10);

        $id->setSize(100);
        $nome->setSize('100%');
        $sigla->setSize('100%');
        $codigo_ibge->setSize('100%');
```

### 🏷️ Rótulos (Labels) no Padrão Adianti
Ao adicionar os campos ao formulário, utilize a classe padrão do framework `new TLabel`.

```php
// Correto no padrão Adianti
$row = $this->form->addFields([new TLabel("Nome", null, '14px', null, '100%'), $nome]);
```

---

**Resumo da regra de decisão:**
- **Padrão FormDin** = Agrupamento por objeto (DEFAULT - Use sempre, a menos que avisado do contrário).
- **Padrão Adianti** = Agrupamento por tipo de configuração (SOB DEMANDA - Use apenas quando solicitado).

---

## 🏁 Checklist de Conclusão

- [ ] Foi aplicado o **Padrão FormDin** por padrão (ou o **Padrão Adianti** apenas se solicitado explicitamente)?
- [ ] No Padrão FormDin, todas as configurações de cada campo estão agrupadas logo abaixo de sua instanciação e separadas por linha em branco?
- [ ] Os rótulos usam `TFormDinLabelField::getObjTLabel(...)` no Padrão FormDin (ou `new TLabel(...)` no Padrão Adianti)?
- [ ] A ordem sugerida de configuração (instanciação → itens → validações → ícones → máscaras → `setMaxLength` → `setSize` → eventos) foi respeitada?
