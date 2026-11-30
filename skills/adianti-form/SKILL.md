---
name: adianti-form
description: >
  Guia completo de Formulários e Componentes de Entrada atualizado para o Adianti Framework 8.7+:
  BootstrapFormBuilder responsivo, TModalForm, TFormSeparator, catálogo de campos (TEntry, TNumeric,
  TDate, TDateTime, TTime, TCombo, TMultiCombo, TDB*, TDBCheckList, TArrowStep, TDBArrowStep,
  TSignaturePad, TFile, TMultiFile, THtmlEditor, TFieldList, TCheckList, TDBSeekButton), máscaras,
  validações, interações dinâmicas (setChangeAction/setExitAction/TForm::sendData/TEntry::changeMask),
  upload (AdiantiFileSaveTrait), Mestre-Detalhe e ciclo CRUD (onSave/onEdit/AdiantiStandardFormTrait).
  Para o estilo de organização do código dos campos (FormDin default vs Adianti), delega à skill
  adianti-form-field-style.
  TRIGGER: formulário, Form.php, BootstrapFormBuilder, TForm, TModalForm, TFormSeparator, TEntry,
  TNumeric, TDate, TDateTime, TTime, TCombo, TMultiCombo, TDBCombo, TDBMultiCombo, TDBUniqueSearch,
  TDBMultiSearch, TCheckGroup, setUseSwitch, TRadioGroup, TFile, TMultiFile, THtmlEditor,
  TSignaturePad, TArrowStep, TDBArrowStep, TFieldList, TCheckList, TDBCheckList, TSeekButton,
  TDBSeekButton, TSortList, TLikertScale, AdiantiStandardFormTrait, AdiantiFileSaveTrait, setMask,
  setNumericMask, setDatabaseMask, changeMask, addValidation, TRequiredValidator, TFieldValidator,
  setChangeAction, setExitAction, TForm::sendData, TCombo::reload, enableField, disableField,
  mestre-detalhe, master-detail.
---

# Skill: Formulários e Componentes de Entrada (Adianti Framework 8.7+)

> [!NOTE]
> Esta skill está **atualizada e pensada para o Adianti Framework 8.7 em diante**, consolidando os capítulos **4.5**, **5.1.1**, **5.2.1**, **5.3.1**, **5.3.3**, **5.3.5** e **6.8.6** do livro e as APIs reais de `system/lib/adianti/widget/form` e `system/lib/adianti/widget/wrapper`.
>
> **Estilo de código:** siga sempre a skill [adianti-form-field-style](../adianti-form-field-style/SKILL.md) para definir qual estilo de escrita aplicar na declaração dos campos (**Padrão FormDin** como default com `TFormDinLabelField::getObjTLabel`, ou **Padrão Adianti** apenas sob demanda explícita).

## 📚 Mapa de Referências (Progressive Disclosure)

Consulte os guias complementares sob demanda conforme a necessidade da tela:

| Assunto | Quando consultar | Arquivo |
| :--- | :--- | :--- |
| **Estilo de Código dos Campos** | Qual padrão aplicar na declaração/ordenação de campos e labels (**FormDin default** vs **Adianti sob demanda**) | [adianti-form-field-style](../adianti-form-field-style/SKILL.md) |
| **Campos, Seleções & Mídia (8.7+)** | Seleções estáticas (`setUseSwitch`, `setBooleanMode`), `TDB*` (`TDBCombo`, `TDBMultiCombo`, `TDBUniqueSearch`, `TDBMultiSearch`, `TDBCheckList`, `TDBArrowStep`), `TDBSeekButton`, `TSortList`, `TLikertScale`, `TSignaturePad`, `THtmlEditor`, Barcode/QRCode, `TImageCropper`, `TFile`/`TMultiFile` + `AdiantiFileSaveTrait` | [fields_and_selections.md](references/fields_and_selections.md) |
| **Máscaras, Validações & Interações (8.7+)** | `setMask`, `TNumeric`, `TEntry::changeMask`, `setDatabaseMask`, validadores nativos e customizados (`TFieldValidator`), `setChangeAction`, `setExitAction`, `TForm::sendData`, `TCombo::reload`, `enableField`/`disableField` e `TFieldList` (com `sendData`/`setTotalUpdateAction`) | [validations_masks_interactions.md](references/validations_masks_interactions.md) |
| **Mestre-Detalhe Completo (Vendas/Pedidos)** | Arquitetura completa de Mestre-Detalhe (`SaleForm` com DataGrid temporária, `generateHiddenFields`, ações de linha, recálculo e gravação atômica em transação) | [adianti-master-detail](../adianti-master-detail/SKILL.md) |

---

## 1. Estilo de Código (Integração Obrigatória)

> [!IMPORTANT]
> Antes de declarar qualquer campo de formulário (`TEntry`, `TCombo`, `TDate`, `TDB*`, etc.), aplique as regras de [adianti-form-field-style](../adianti-form-field-style/SKILL.md):
> - **Padrão FormDin (Default):** agrupe todas as configurações imediatamente abaixo da instanciação de cada campo e use `TFormDinLabelField::getObjTLabel("Label", $obrigatorio)`.
> - **Padrão Adianti (Sob demanda):** aplique apenas quando o usuário solicitar explicitamente (todas as instanciações primeiro + `new TLabel(...)`).

---

## 2. `BootstrapFormBuilder`, Layout em Colunas & Responsividade (`4.5.3`–`4.5.7`, `6.8.6`)

| Recurso | Como aplicar | Observação |
| :--- | :--- | :--- |
| **Tamanho responsivo (`6.8.6`)** | `$field->setSize('100%')` ou `$this->form->setFieldSizes('100%')` | Evite larguras fixas em `px`; use percentual para adaptar a mobile/desktop |
| **Proporções de colunas (`4.5.4`)** | `$row = $this->form->addFields(...); $row->layout = ['col-sm-2', 'col-sm-6', 'col-sm-4'];` | Soma dos `col-sm-*` deve fechar em 12 |
| **Labels acima dos campos (`4.5.5`)** | `$this->form->setFieldSizes('100%');` + colocar `[label, campo]` no mesmo slot | Ideal para formulários densos com múltiplos campos por linha |
| **Abas e Divisórias (`4.5.3`–`4.5.4`, 8.7+)** | `$this->form->appendPage('Dados');` / `$this->form->addContent([new TFormSeparator('Seção')]);` | Use `TFormSeparator` nativo em vez de `TLabel` com CSS inline |
| **Acessibilidade** | `$this->form->generateAria();` | Gera atributos `aria-label` automaticamente |
| **Formulário Modal (`4.5.6`)** | `new TModalForm('form_login')` + `$this->form->addRowField('Login', $login, true)` | Ideal para diálogos curtos (ex: login); desligue floating label (`false`) em combos/checks/radios |
| **Postagem Estática (`4.5.7`)** | `public static function onSend($param)` | Não recarrega o HTML do form; leia de `$param` e atualize a tela via `TForm::sendData()` |

---

## 3. Catálogo Resumido de Componentes (`4.5.1`, Adianti 8.7+)

| Categoria | Classes Principais |
| :--- | :--- |
| **Texto & Números** | `TEntry`, `TPassword`, `TText`, `THidden`, `TNumeric`, `TSpinner`, `TSlider`, `TMultiEntry`, `TColor`, `TIcon`, `TFormSeparator` |
| **Data & Hora** | `TDate`, `TDateTime`, `TTime` |
| **Seleção Estática** | `TCombo`, `TRadioGroup`, `TCheckGroup`, `TSelect`, `TUniqueSearch`, `TMultiSearch`, `TMultiCombo`, `TLikertScale`, `TSortList`, `TArrowStep` |
| **Seleção de Banco (`TDB*`)** | `TDBCombo`, `TDBUniqueSearch`, `TDBMultiSearch`, `TDBRadioGroup`, `TDBCheckGroup`, `TDBSelect`, `TDBMultiCombo`, `TDBEntry`, `TDBSeekButton`, `TDBSortList`, `TDBArrowStep`, `TDBCheckList` |
| **Ricos, Mídia & Leitores** | `THtmlEditor`, `TFile`, `TMultiFile`, `TImageCropper`, `TImageCapture`, `TSignaturePad`, `TBarCodeInputReader`, `TQRCodeInputReader` |
| **Listas / Itens Dinâmicos** | `TFieldList` (linhas repetíveis `campo[]`), `TCheckList` (checklist multi-coluna), `TSeekButton` |

---

## 4. Ciclo CRUD do Formulário (`5.1.1`, `5.2.1`, `4.5.25`)

| Abordagem | Quando usar |
| :--- | :--- |
| **`AdiantiStandardFormTrait`** (`5.1.1`) | Cadastros muito simples sem regra customizada no `onSave`/`onEdit` (`setDatabase`, `setActiveRecord`, `protected $form`) |
| **Controle Manual (`onSave`/`onEdit`/`onClear`)** (`5.2.1`) | **Padrão do projeto** (`adianti-codegen`): permite regras de negócio, uploads (`AdiantiFileSaveTrait`), mestre-detalhe e redirecionamento |
| **Formulário MVC Reutilizável** (`4.5.25`) | Classe em `app/view/` estendendo `BootstrapFormBuilder` (só layout/campos), instanciada por múltiplos controllers que injetam suas próprias `addAction()` |

### Padrão Manual (`onSave`, `onEdit`, `onClear`)
```php
public function onSave($param = null)
{
    try {
        TTransaction::open(self::$database);
        $this->form->validate();
        $data = $this->form->getData();

        $object = new Pessoa;
        $object->fromArray((array) $data);
        $object->store();

        $data->{self::$primaryKey} = $object->{self::$primaryKey};
        $this->form->setData($data); // Mantém o ID no form para evitar duplicação ao salvar novamente

        TTransaction::close();
        new TMessage('info', 'Registro salvo com sucesso.', new TAction(['PessoaList', 'onShow']));
    } catch (Exception $e) {
        new TMessage('error', $e->getMessage());
        $this->form->setData($this->form->getData()); // Preserva dados digitados em caso de erro
        TTransaction::rollback();
    }
}

public function onEdit($param)
{
    try {
        if (isset($param['key'])) {
            TTransaction::open(self::$database);
            $object = new Pessoa($param['key']);
            $this->form->setData($object);
            TTransaction::close();
        } else {
            $this->form->clear(true);
        }
    } catch (Exception $e) {
        new TMessage('error', $e->getMessage());
        TTransaction::rollback();
    }
}

public function onClear($param)
{
    $this->form->clear(true);
}
```

> [!CAUTION]
> No `catch` do `onSave()`, sempre chame `$this->form->setData($this->form->getData())` e `TTransaction::rollback()`, para que o usuário não perca tudo o que digitou ao corrigir um erro de validação ou banco.

---

## 🏁 Checklist de Conclusão

- [ ] O estilo de código dos campos seguiu [adianti-form-field-style](../adianti-form-field-style/SKILL.md) (**Padrão FormDin** por default, ou **Padrão Adianti** sob demanda)?
- [ ] Todos os campos usam largura percentual (`setSize('100%')` ou `calc(...)`) para responsividade (`6.8.6`)?
- [ ] Todo campo `NOT NULL` do banco possui `addValidation(..., new TRequiredValidator)`?
- [ ] Campos de data/hora possuem `setMask(...)` e `setDatabaseMask(...)`?
- [ ] Para tabelas grandes de FK, foi usado `TDBUniqueSearch`/`TDBMultiSearch` ou `TDBSeekButton` em vez de `TDBCombo`?
- [ ] `onSave()` e `onEdit()` usam `try/catch` com `TTransaction::open/close/rollback`, `validate()`, `setData()` no `catch` e retorno do ID salvo ao formulário?
