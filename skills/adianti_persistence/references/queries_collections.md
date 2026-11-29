# Consultas, Critérios, Coleções e Agregações

Referência completa para `TCriteria`, `TFilter`, `TRepository` e Fluent API estática de `TRecord` no Adianti Framework 8.

---

## 1. API de Critérios (`TCriteria` e `TFilter`)

Por padrão, `$criteria->add()` combina filtros com `TExpression::AND_OPERATOR`. Passe `TExpression::OR_OPERATOR` como 2º argumento para usar `OR`.

### Operadores e Recursos de `TFilter`

```php
// 1. Operador OR
$criteria = new TCriteria;
$criteria->add(new TFilter('age', '<', 16), TExpression::OR_OPERATOR);
$criteria->add(new TFilter('age', '>', 60), TExpression::OR_OPERATOR);
// (age < 16 OR age > 60)

// 2. BETWEEN (4 parâmetros)
$criteria = new TCriteria;
$criteria->add(new TFilter('age', 'BETWEEN', 16, 60));
// (age BETWEEN 16 AND 60)

// 3. IN e NOT IN (números ou strings)
$criteria = new TCriteria;
$criteria->add(new TFilter('state', 'IN', ['RS', 'SC', 'PR']));
$criteria->add(new TFilter('state', 'NOT IN', ['AC', 'PI']));

// 4. LIKE
$criteria = new TCriteria;
$criteria->add(new TFilter('nome', 'like', 'pedro%'), TExpression::OR_OPERATOR);
$criteria->add(new TFilter('nome', 'like', 'maria%'), TExpression::OR_OPERATOR);

// 5. IS / IS NOT NULL
$criteria = new TCriteria;
$criteria->add(new TFilter('cellphone', 'IS NOT', NULL));
$criteria->add(new TFilter('gender', '=', 'F'));

// 6. Subquery (encapsulada entre parênteses)
$criteria = new TCriteria;
$criteria->add(new TFilter('id', 'IN', '(SELECT customer_id FROM purchases)'));

// 7. Expressão SQL sem aspas/escape (prefixo NOESC:)
$criteria = new TCriteria;
$criteria->add(new TFilter('birthdate', '<=', "NOESC:date(now()) - '2 years'::interval"));

// 8. Critérios compostos (aninhando TCriteria)
$c1 = new TCriteria;
$c1->add(new TFilter('gender', '=', 'F'));
$c1->add(new TFilter('age', '>', 18));

$c2 = new TCriteria;
$c2->add(new TFilter('gender', '=', 'M'));
$c2->add(new TFilter('age', '<', 16));

$criteria = new TCriteria;
$criteria->add($c1, TExpression::OR_OPERATOR);
$criteria->add($c2, TExpression::OR_OPERATOR);
// ((gender = 'F' AND age > 18) OR (gender = 'M' AND age < 16))
```

### Atalho Rápido (`TCriteria::create`)

Quando todos os filtros usam `=` combinados por `AND`:

```php
$criteria = TCriteria::create([
    'state_id' => 5,
    'gender'   => 'M',
]);
// (state_id = 5 AND gender = 'M')
```

---

## 2. Carregamento, Contagem, Projeção e Paginação

### Via `TRepository` e `getObjects()`

```php
$criteria = new TCriteria;
$criteria->add(new TFilter('gender', '=', 'F'));
$criteria->setProperty('order', 'id');
$criteria->setProperty('direction', 'asc');
$criteria->setProperty('limit', 10);
$criteria->setProperty('offset', 20);

$repository = new TRepository('Customer');
$customers  = $repository->load($criteria);  // array de objetos Customer
$total      = $repository->count($criteria); // apenas COUNT(*), sem carregar objetos

// Atalho estático com TCriteria
$customers = Customer::getObjects($criteria);
```

### Paginação em Listagens (`setProperties` e `resetProperties` — Cap. 5.1.5)

> [!IMPORTANT]
> Ao reutilizar o mesmo `$criteria` para contar o total de registros de um paginador (`$repository->count($criteria)`), chame **`$criteria->resetProperties()`** antes do `count()`. Caso contrário, `limit`, `offset` e `order` interferem na contagem total.

```php
$criteria = new TCriteria;

if (empty($param['order'])) {
    $param['order']     = 'id';
    $param['direction'] = 'asc';
}

// Aplica automaticamente order, direction e offset vindos da URL/paginação
$criteria->setProperties($param);
$criteria->setProperty('limit', 10);

// Exemplo de filtro por unidade logada (Template multiunit - Cap. 6.3.1)
$criteria->add(new TFilter('system_unit_id', '=', TSession::getValue('userunitid')));

$repository = new TRepository('Customer');
$objects    = $repository->load($criteria);

// Limpa limit/offset/order antes de contar o total para o paginador
$criteria->resetProperties();
$count = $repository->count($criteria);
```

### Via Fluent API (`where`, `orWhere`, `select`, `orderBy`, `take`, `skip`)

```php
// Contagem rápida
$count = Customer::where('gender', '=', 'M')
                 ->where('name', 'like', 'A%')
                 ->count();

// Carregamento filtrado com OR
$customers = Customer::where('status', '=', 'A')
                     ->orWhere('status', '=', 'P')
                     ->load();

// Carregamento otimizado selecionando apenas colunas necessárias (reduz uso de memória)
$customers = Customer::select('id', 'name')
                     ->where('gender', '=', 'M')
                     ->orderBy('name', 'asc')
                     ->load();

// Carregamento paginado: take = limit, skip = offset
$page = Customer::orderBy('id', 'asc')
                ->take(10)
                ->skip(20)
                ->load();
```

---

## 3. Subconsultas Seguras (Prepared Statements `:[{$var}]:`)

> [!IMPORTANT]
> Ao interpolar variáveis PHP dentro de subqueries ou funções SQL na Fluent API / `TFilter`, **sempre** envolva o valor com `:[{$variavel}]:`. Isso instrui o Adianti a enviar o valor como parâmetro de **Prepared Statement**, prevenindo SQL Injection.

```php
$skill_id = 1;

$customers = Customer::where(
    'id',
    'in',
    "(SELECT customer_id FROM customer_skill WHERE skill_id = :[{$skill_id}]:)"
)->load();
```

---

## 4. Listas Simples Indexadas (`getIndexedArray`)

Retorna um array associativo `[chave => valor]` sem precisar montar loops manuais. Aceita nomes simples de colunas ou **máscaras** entre `{chaves}` (inclusive relações via lazy load, ex: `{cidade->nome}`).

```php
// Todos os registros: [id => description]
$products = Product::getIndexedArray('id', 'description');

// Com máscaras em chave e valor
$products = Product::getIndexedArray('key:{id}', '{id} - {description}');

// Filtrado e ordenado com Fluent API
$products = Product::where('unity', '=', 'PC')
                   ->orderBy('description')
                   ->getIndexedArray('id', 'description');

// Filtrando por lista de IDs
$products = Product::where('id', 'in', [1, 2, 3, 4])
                   ->orderBy('id')
                   ->getIndexedArray('id', 'description');
```

---

## 5. Agregações e Agrupamentos

Retornam um **valor escalar** quando usadas sem `groupBy()`, ou um **array de objetos** quando precedidas por `groupBy()`.

| Método | Função SQL |
| :--- | :--- |
| `sumBy($col, $alias = null)` | `SUM(col)` |
| `countBy($col, $alias = null)` | `COUNT(col)` |
| `countDistinctBy($col, $alias = null)` | `COUNT(DISTINCT col)` |
| `avgBy($col, $alias = null)` | `AVG(col)` |
| `minBy($col, $alias = null)` | `MIN(col)` |
| `maxBy($col, $alias = null)` | `MAX(col)` |
| `sumByAnd($col, $alias = null)` | Acumula mais um `SUM` na mesma query |
| `countByAnd($col, $alias = null)` | Acumula mais um `COUNT` na mesma query |
| `groupBy($cols)` | Agrupa resultados (`'col1, col2'`) |

```php
// Escalar simples
$totalGeral = Sale::sumBy('total');
$distintos  = Sale::countDistinctBy('total');

// Com filtro (retorna número)
$totalPeriodo = Sale::where('date', '>', '2025-01-01')
                    ->where('date', '<', '2025-12-31')
                    ->sumBy('total');

// Agrupado (retorna array de objetos)
$porDiaCliente = Sale::groupBy('date, customer_id')
                     ->sumBy('total', 'total_alias');

// Múltiplas totalizações na mesma consulta
$resumoPorDia = Sale::groupBy('date')
                    ->countByAnd('total', 'qtd')
                    ->sumBy('total', 'soma');

// Máximo por data após filtro
$maximos = Sale::where('date', '>', '2025-01-01')
               ->groupBy('date')
               ->maxBy('total', 'max_value');
```

---

## 6. Alteração em Lote (Batch Update)

Evita carregar e salvar objetos um a um quando a alteração é uniforme (gera um único `UPDATE`).

```php
// 1. Via TRepository
$criteria = new TCriteria;
$criteria->add(new TFilter('id', 'IN', [1, 2, 3, 4]));
$criteria->add(new TFilter('status', '=', 'C'));

$repos = new TRepository('Customer');
$repos->update(['gender' => 'F'], $criteria);

// 2. Via Fluent API
Customer::where('id', 'IN', [1, 2, 3, 4])
        ->where('status', '=', 'C')
        ->set('gender', 'M')
        ->update();

// 3. Usando função de banco de dados com Prepared Statements seguros (:[var]:)
$find    = 'João';
$replace = 'Joao';
Customer::set('nome', "replace(nome, :[{$find}]:, :[{$replace}]:)")
        ->update();

// 4. Expressão sobre a própria coluna (sem aspas via prefixo NOESC:)
Product::where('id', 'IN', [1, 2, 3, 4])
       ->where('unity', '=', 'PC')
       ->set('sale_price', 'NOESC:sale_price * 1.2')
       ->update();
```

---

## 7. Exclusão em Lote (Batch Delete)

Exclui registros com uma única instrução SQL, sem carregá-los em memória.

> [!CAUTION]
> Por padrão, `TRepository::delete($criteria, $callObjectLoad = FALSE)` executa um `DELETE` (ou `UPDATE deleted_at` com Soft Delete) direto, **sem** disparar `onBeforeDelete`/`onAfterDelete` de cada objeto individual, a menos que `$callObjectLoad = TRUE`.

```php
// Via TRepository
$criteria = new TCriteria;
$criteria->add(new TFilter('address', 'like', 'Rua Porto%'));
$criteria->add(new TFilter('gender', '=', 'M'));

$repository = new TRepository('Customer');
$repository->delete($criteria);

// Via Fluent API
Customer::where('address', 'like', 'Rua Porto%')
        ->where('gender', '=', 'M')
        ->delete();
```

---

## 8. Transformação de Coleções (`transform`)

Aplica uma função anônima a cada objeto carregado antes de retornar a lista final:

```php
$list = Customer::where('id', '>', 1)->transform(function ($object) {
    $object->name    = 'Caro ' . strtoupper($object->name);
    $object->address = strtoupper($object->address);
});
```
