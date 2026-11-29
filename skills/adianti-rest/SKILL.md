---
name: Adianti REST Services
description: >
  Guia completo para criação, segurança, rotas e consumo de Web Services REST, RESTful e JWT
  no Adianti Framework 8 (AdiantiRecordService, AdiantiRestService, strict_request, ATTRIBUTES,
  REST_KEY, rest-secure.php, .htaccess RESTful, countAll, filtros, request_log e endpoints
  nativos /users e /user-groups do Template).
  TRIGGER: REST, RESTful, API, Web Service, JWT, Bearer, Basic Auth, AdiantiRecordService,
  AdiantiRestService, REST_KEY, ATTRIBUTES, strict_request, rest.php, rest-secure.php,
  request_log, endpoint, /users.
---

# 🌐 Adianti REST Services Skill (Adianti Framework 8)

> [!NOTE]
> Este guia estabelece os padrões oficiais para criar, proteger, auditar e consumir Web Services REST, RESTful e JWT no Adianti Framework 8 / Template.
> Para exemplos completos de consumo em **PHP, JavaScript e cURL** e uso dos endpoints nativos **`/users` e `/user-groups`**, consulte [consumption_and_users.md](./references/consumption_and_users.md).

---

## 📐 Padrões Técnicos

| Elemento | Regra | Detalhamento |
| :--- | :--- | :--- |
| **Classe Base (CRUD)** | Herdar de `AdiantiRecordService` | Herda `load()`, `store()`, `delete()`, `loadAll()`, `deleteAll()`, `countAll()` e `handle()`. |
| **Service Customizado (sem CRUD de 1 tabela)** | Implementar `AdiantiRestService` | Obrigatório quando `'strict_request' => '1'` (Adianti 8.1+): `class MinhaService implements AdiantiRestService`. |
| **Constantes Obrigatórias** | `DATABASE`, `ACTIVE_RECORD` | `DATABASE` aponta para `app/config/<conexao>.php` (ou `.ini` legado) e `ACTIVE_RECORD` para a Model `TRecord`. |
| **Filtro de Atributos Expostos** | `const ATTRIBUTES = [...]` | **Recomendado em produção:** limita quais colunas da Model retornam no JSON (protege senhas, CPF, tokens). |
| **Segurança por Classe (v8+)** | `const REST_KEY = '...'` | Define uma chave Basic exclusiva para aquele Service sem depender da chave global `rest_key`. |
| **Rotas RESTful** | 3 regras no `.htaccess` por recurso | Mapeia `/recurso/<id>`, `/recurso/<id>/<metodo>` e `/recurso` (requer `AllowOverride All` no Apache). |
| **Autenticação JWT** | Rota `/auth/<user>/<senha>` | Mapeada para `ApplicationAuthenticationRestService::getToken`. Token expira em **3 horas** (default) e cria sessão temporária (`TSession::getValue('login')`). |
| **Transações em Métodos Próprios** | `TTransaction::open()` / `close()` + `try/catch/rollback()` | Sempre encapsule operações manuais em `try/catch` chamando `TTransaction::rollback()` em caso de erro. |
| **Auditoria de Requisições** | `request_log` em `application.php` | Habilita `SystemRequestLogService` com `'request_log_types' => 'cli,web,rest'` gravando em `system_request_log`. |

---

## 🚀 Habilitação e Pré-Requisitos do Servidor

Pré-requisitos no diretório raiz do Template:
1. **Apache:** habilitar `AllowOverride All` no `apache2.conf`/`httpd.conf` para leitura do `.htaccess`.
2. **Rotas:** renomear `htaccess-dist` para `.htaccess`.
3. **Servidor REST:**
   - **RESTful Seguro com Basic / JWT (Recomendado):** renomear `rest-secure.php.dist` para `rest.php`.
   - **REST Comum (sem segurança nativa):** renomear `rest.php.dist` para `rest.php`.
4. **Classes de Autenticação (Template):** garantir presença de `app/service/auth/ApplicationAuthenticationRestService.php` e `ApplicationAuthenticationService.php`.

> [!WARNING]
> **HTTPS Obrigatório:** nunca trafegue `Authorization: Basic` ou credenciais de `/auth/<user>/<senha>` em HTTP puro — como Basic não criptografa o cabeçalho, utilize **HTTPS** em produção. Ao usar `rest.php.dist` puro, implemente controle explícito de acesso antes de expor o endpoint.

---

## 🛠️ Como Criar uma Classe de Serviço

### 1. Model (`TRecord`)
Crie ou reutilize a Model em `app/model/` seguindo rigorosamente a skill [adianti_persistence](../adianti_persistence/SKILL.md).

### 2. Service CRUD (`AdiantiRecordService`)
Crie em `app/service/<Modulo>/<Entidade>RestService.php`:

```php
<?php

class ContactRestService extends AdiantiRecordService
{
    const DATABASE      = 'contacts';            // app/config/contacts.php
    const ACTIVE_RECORD = 'Contact';             // app/model/Contact.php
    const ATTRIBUTES    = ['id', 'name', 'email']; // Opcional: restringe campos expostos no JSON

    // Opcional (Adianti 8+): chave exclusiva para este Service (sobrescreve a global)
    // const REST_KEY = 'chave_secreta_forte_desta_classe';

    /**
     * Exemplo de método personalizado com controle transacional seguro
     */
    public static function getBetween($request)
    {
        try {
            TTransaction::openFake(self::DATABASE); // openFake para consulta somente leitura
            $response = [];

            $all = Contact::where('id', '>=', $request['from'])
                          ->where('id', '<=', $request['to'])
                          ->load();

            foreach ($all as $contact) {
                $response[] = $contact->toArray(self::ATTRIBUTES);
            }

            TTransaction::close();
            return $response;
        } catch (Exception $e) {
            TTransaction::rollback();
            throw $e;
        }
    }
}
```

### 3. Service Personalizado sem Herdar `AdiantiRecordService` (Strict Requests — v8.1+)

> [!IMPORTANT]
> Se `'strict_request' => '1'` estiver ativo em `app/config/application.php` (Cap. 6.3.8), qualquer Service que **não** estenda `AdiantiRecordService` **deve** implementar a interface `AdiantiRestService`, caso contrário o framework bloqueia a execução.

```php
<?php

class IntegracaoExternaService implements AdiantiRestService
{
    public static function consultarStatus($request)
    {
        return ['online' => true, 'timestamp' => date('c')];
    }
}
```

---

## 🔗 Rotas `.htaccess` e Matriz de Endpoints

### 1. Regras no `.htaccess` (3 regras por recurso RESTful)

```apache
# RESTFUL routes (substitua "contacts" e "ContactRestService")
RewriteRule ^contacts/([A-Za-z0-9]*)$ rest.php?class=ContactRestService&method=handle&id=$1&%{QUERY_STRING} [NC]
RewriteRule ^contacts/([A-Za-z-_0-9]*)/([A-Za-z-_0-9]*)$ rest.php?class=ContactRestService&method=$2&id=$1&%{QUERY_STRING} [NC]
RewriteRule ^contacts$ rest.php?class=ContactRestService&method=handle&%{QUERY_STRING} [NC]

# Rota de geração de Token JWT
RewriteRule ^auth/([A-Za-z0-9]*)/([A-Za-z0-9]*)$ rest.php?class=ApplicationAuthenticationRestService&method=getToken&login=$1&password=$2&%{QUERY_STRING} [NC]
```

### 2. Matriz de Operações (`AdiantiRecordService`)

| Operação | RESTful (Verbo + Rota) | REST Tradicional (`rest.php`) | Parâmetros / Payload |
| :--- | :--- | :--- | :--- |
| **Carregar 1** | `GET /contacts/1` | `GET` `method=load&id=1` | `id` |
| **Listar vários** | `GET /contacts` | `GET` `method=loadAll` | `filters` (`[['campo','op','val']]`), `order`, `direction`, `limit`, `offset` |
| **Contar vários** | — *(ou rota customizada)* | `GET` `method=countAll` | `filters` |
| **Criar** | `POST /contacts` | `POST` `method=store` | JSON/body com atributos (sem `id`) |
| **Alterar** | `PUT /contacts/1` | `POST` `method=store` | JSON/body com atributos (com `id`) |
| **Excluir 1** | `DELETE /contacts/1` | `POST` `method=delete` | `id` |
| **Excluir vários** | `DELETE /contacts` | `POST` `method=deleteAll` | `filters` (`[['id','>',5]]`) |
| **Método próprio** | `GET /contacts/1/name` | `GET`/`POST` `method=getBetween` | Parâmetros livres em `$request` |

> [!TIP]
> O Template também já traz endpoints RESTful prontos para gestão de usuários (`/users` — `GET`, `POST`, `PUT`, `DELETE`) e vínculos de grupo (`/user-groups` — `POST`). Veja exemplos prontos em [consumption_and_users.md](./references/consumption_and_users.md).

---

## 🛡️ Configuração de Segurança e Logs (`app/config/application.php`)

```php
<?php
return [
    'general' => [
        'timezone'            => 'America/Sao_Paulo',
        'language'            => 'pt',
        'application'         => 'template',
        'theme'               => 'adminbs5',
        'strict_request'      => '1', // Restringe execução a TPage/TWindow/AdiantiController, AdiantiRecordService/AdiantiRestService e AdiantiJob
        'rest_key'            => 'sua_chave_global_forte', // Basic Auth global
        'seed'                => 'semente_criptografica_forte_jwt', // Assinatura JWT
        'request_log'         => '1', // Opcional: audita chamadas em system_request_log
        'request_log_service' => 'SystemRequestLogService',
        'request_log_types'   => 'cli,web,rest',
    ],
];
```

### Quando escolher cada modelo de autorização

| Modelo | Header HTTP | Quando usar |
| :--- | :--- | :--- |
| **Chave Global (`rest_key`)** | `Authorization: Basic <rest_key>` | Integrações sistema-a-sistema onde o perfil de usuário não é relevante. |
| **Chave por Classe (`const REST_KEY`)** | `Authorization: Basic <REST_KEY>` | Isolar integrações diferentes por Service com chaves independentes (v8+). |
| **Token JWT (Bearer)** | `Authorization: Bearer <token>` | Quando o usuário logado importa (permissões, `TSession::getValue('login')`, logs de auditoria). Expira em **3 horas** (default). |

---

## 🏁 Checklist de Conclusão

- [ ] `rest-secure.php.dist` foi renomeado para `rest.php` e `htaccess-dist` para `.htaccess` (com `AllowOverride All` no Apache)?
- [ ] `rest_key`, `seed` (para JWT) e, quando aplicável, `strict_request` e `request_log` (`rest`) foram configurados em `app/config/application.php`?
- [ ] A classe de serviço foi criada em `app/service/` herdando `AdiantiRecordService` (ou implementando `AdiantiRestService` para serviços customizados)?
- [ ] Constantes `DATABASE` (apontando para `app/config/<db>.php`) e `ACTIVE_RECORD` foram definidas, e `const ATTRIBUTES` foi configurado se houver campos sensíveis na Model?
- [ ] As 3 rotas RESTful do recurso (e `/auth/...` para JWT) foram adicionadas ao `.htaccess`?
- [ ] Métodos personalizados encapsulam `TTransaction::open`/`openFake` e `close()` dentro de `try/catch` com `TTransaction::rollback()`?
- [ ] Os testes de integração validaram o cabeçalho (`Basic` ou `Bearer`), o retorno JSON `{"status":"success","data":...}` e uso de HTTPS em produção?
