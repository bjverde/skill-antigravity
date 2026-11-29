---
name: adianti-form
description: >
  Guia completo de Formulários e Componentes de Entrada no Adianti Framework 8:
  estilo de código de campos (Padrão FormDin default com TFormDinLabelField vs Adianti sob demanda),
  BootstrapFormBuilder responsivo, TModalForm, catálogo de campos (TEntry, TDate, TCombo, TDB*,
  TFile, TMultiFile, THtmlEditor, TFieldList, TCheckList, TDBSeekButton), máscaras, validações,
  interações dinâmicas (setChangeAction/setExitAction/TForm::sendData), upload (AdiantiFileSaveTrait),
  Mestre-Detalhe e ciclo CRUD (onSave/onEdit/AdiantiStandardFormTrait).
  TRIGGER: formulário, Form.php, BootstrapFormBuilder, TForm, TModalForm, TEntry, TDate, TDateTime,
  TCombo, TDBCombo, TDBUniqueSearch, TDBMultiSearch, TCheckGroup, TRadioGroup, TFile, TMultiFile,
  THtmlEditor, TFieldList, TCheckList, TSeekButton, TDBSeekButton, TSortList, TLikertScale,
  TFormDinLabelField, AdiantiStandardFormTrait, AdiantiFileSaveTrait, setMask, setNumericMask,
  setDatabaseMask, addValidation, TRequiredValidator, TFieldValidator, setChangeAction, setExitAction,
  TForm::sendData, TCombo::reload, enableField, disableField, mestre-detalhe, master-detail,
  padrão FormDin, estilo de campo, form field style.
---

# Skill: Formulários e Componentes de Entrada (Adianti Framework 8)

> [!NOTE]
> Esta skill consolida os padrões de estilo de campos do projeto e os capítulos **4.5**, **5.1.1**, **5.2.1**, **5.3.1**, **5.3.3**, **5.3.5** e **6.8.6** do livro do Adianti Framework 8 para construção de formulários (`BootstrapFormBuilder`, `TForm`, `TModalForm`), campos, máscaras, validações, interações dinâmicas, uploads e mestre-detalhe.

## 📚 Mapa de Referências (Progressive Disclosure)

Consulte os guias complementares sob demanda conforme a necessidade da tela:

| Assunto | Quando consultar | Arquivo |
| :--- | :--- | :--- |
| **Campos, Seleções & Mídia** | Seleções estáticas, `TDB*` (`TDBCombo`, `TDBUniqueSearch`, `TDBMultiSearch`), `TDBSeekButton`, `TCheckList`, `TSortList`, `TLikertScale`, `THtmlEditor`, Barcode/QRCode, `TImageCropper`, `TFile`/`TMultiFile` + `AdiantiFileSaveTrait` | [fields_and_selections.md](references/fields_and_selections.md) |
| **Máscaras, Validações, Interações & Mestre-Detalhe** | `setMask`, `setNumericMask`, `setDatabaseMask`, validadores nativos e customizados (`TFieldValidator`), `setChangeAction`, `setExitAction`, `TForm::sendData`, `TCombo::reload`, `enableField`/`disableField`, `TFieldList` e Mestre-Detalhe | [validations_masks_interactions.md](references/validations_masks_interactions.md) |

---

## 1. Estilo de Código para Campos do Projeto (Regra Obrigatória)

| Padrão | Quando Usar | Organização do Código | Rótulos (Labels) |
| :--- | :--- | :--- | :--- |
| **FormDin (Default)** | Sempre que o usuário não especificar outro padrão | Todas as configurações agrupadas imediatamente abaixo da instanciação de cada campo | `TFormDinLabelField::getObjTLabel("Label", $obrigatorio)` |
| **Adianti (Sob Demanda)** | Apenas quando o usuário solicitar explicitamente | Todas as instanciações primeiro, seguidas por blocos agrupados por tipo de configuração | `new TLabel("Label", ...)` |

> [!IMPORTANT]
> Se o usuário não especificar qual padrão utilizar, **utilize sempre o Padrão FormDin** (agrupamento por objeto + `TFormDinLabelField::getObjTLabel`).

### Padrão FormDin (🏆 Default)
Cada campo é um bloco lógico contínuo, separado do próximo por uma linha em branco, seguindo preferencialmente a ordem: **1. Instanciação → 2. Itens (`addItems`) → 3. Validações (`addValidation`) → 4. Ícones (`setInnerIcon`) → 5. Máscaras (`setMask`/`setNumericMask`/`setDatabaseMask`) → 6. Limite (`setMaxLength`) → 7. Tamanho (`setSize`) → 8. Eventos/Estado (`setChangeAction`, `setExitAction`, `enableSearch`, `setEditable`)**.

```php
$nome = new TEntry('nome');
$nome->addValidation('Nome', new TRequiredValidator);
$nome->setMaxLength(255);
$nome->setSize('100%');

$cpf = new TEntry('cpf');
$cpf->addValidation('CPF', new TRequiredValidator);
$cpf->addValidation('CPF', new TCPFValidator);
$cpf->setMask('999.999.999-99', true);
$cpf->setMaxLength(14);
$cpf->setSize('100%');

// Rótulo no Padrão FormDin (2º parâmetro: true = obrigatório, false = opcional)
$this->form->addFields([TFormDinLabelField::getObjTLabel('Nome', true), $nome]);
$this->form->addFields([TFormDinLabelField::getObjTLabel('CPF', true), $cpf]);
```

### Padrão Adianti (⚠️ Apenas sob demanda explícita)
Instancie todos os campos primeiro, depois agrupe validações, `setEditable`, `setMaxLength`, `setSize`, etc., e use `new TLabel(...)`.

```php
$id   = new TEntry('id');
$nome = new TEntry('nome');

$nome->addValidation('Nome', new TRequiredValidator);

$id->setEditable(false);
$nome->setMaxLength(255);

$id->setSize('100%');
$nome->setSize('100%');

$this->form->addFields([new TLabel('Nome'), $nome]);
```

---

## 2. `BootstrapFormBuilder`, Layout em Colunas & Responsividade (`4.5.3`–`4.5.7`, `6.8.6`)

| Recurso | Como aplicar | Observação |
| :--- | :--- | :--- |
| **Tamanho responsivo (`6.8.6`)** | `$field->setSize('100%')` ou `$this->form->setFieldSizes('100%')` | Evite larguras fixas em `px`; use percentual para adaptar a mobile/desktop |
| **Proporções de colunas (`4.5.4`)** | `$row = $this->form->addFields(...); $row->layout = ['col-sm-2', 'col-sm-6', 'col-sm-4'];` | Soma dos `col-sm-*` deve fechar em 12 |
| **Labels acima dos campos (`4.5.5`)** | `$this->form->setFieldSizes('100%');` + colocar `[label, campo]` no mesmo slot | Ideal para formulários densos com múltiplos campos por linha |
| **Abas e Divisórias (`4.5.3`–`4.5.4`)** | `$this->form->appendPage('Dados Gerais');` / `$this->form->addContent([$sep]);` | Organiza formulários extensos sem sobrecarregar a tela |
| **Acessibilidade** | `$this->form->generateAria();` | Gera atributos `aria-label` automaticamente |
| **Formulário Modal (`4.5.6`)** | `new TModalForm('form_login')` + `$this->form->addRowField('Login', $login, true)` | Ideal para diálogos curtos (ex: login); desligue floating label (`false`) em combos/checks/radios |
| **Postagem Estática (`4.5.7`)** | `public static function onSend($param)` | Não recarrega o HTML do form; leia de `$param` e atualize a tela via `TForm::sendData()` |

---

## 3. Catálogo Resumido de Componentes (`4.5.1`)

| Categoria | Classes Principais |
| :--- | :--- |
| **Texto & Números** | `TEntry`, `TPassword`, `TText`, `THidden`, `TNumeric`, `TSpinner`, `TSlider`, `TMultiEntry`, `TColor`, `TIcon` |
| **Data & Hora** | `TDate`, `TDateTime`, `TTime` |
| **Seleção Estática** | `TCombo`, `TRadioGroup`, `TCheckGroup`, `TSelect`, `TUniqueSearch`, `TMultiSearch`, `TMultiCombo`, `TLikertScale`, `TSortList` |
| **Seleção de Banco (`TDB*`)** | `TDBCombo`, `TDBUniqueSearch`, `TDBMultiSearch`, `TDBRadioGroup`, `TDBCheckGroup`, `TDBSelect`, `TDBMultiCombo`, `TDBEntry`, `TDBSeekButton`, `TDBSortList`, `TDBArrowStep` |
| **Ricos, Mídia & Leitores** | `THtmlEditor`, `TFile`, `TMultiFile`, `TImageCropper`, `TImageCapture`, `TBarCodeInputReader`, `TQRCodeInputReader` |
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

- [ ] Foi aplicado o **Padrão FormDin** por padrão (agrupamento por campo + `TFormDinLabelField::getObjTLabel`), ou o **Padrão Adianti** apenas se solicitado explicitamente?
- [ ] Todos os campos usam largura percentual (`setSize('100%')` ou `calc(...)`) para responsividade (`6.8.6`)?
- [ ] Todo campo `NOT NULL` do banco possui `addValidation(..., new TRequiredValidator)`?
- [ ] Campos de data/hora possuem `setMask(...)` e `setDatabaseMask(...)`?
- [ ] Para tabelas grandes de FK, foi usado `TDBUniqueSearch`/`TDBMultiSearch` ou `TDBSeekButton` em vez de `TDBCombo`?
- [ ] `onSave()` e `onEdit()` usam `try/catch` com `TTransaction::open/close/rollback`, `validate()`, `setData()` no `catch` e retorno do ID salvo ao formulário?
