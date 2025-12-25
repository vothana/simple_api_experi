# Variable System - Complete Implementation Guide

## ✅ Implementation Status

All requirements have been implemented and verified:

### 1. ✅ Environment Variables (Config Panel)

- **Location**: Config Panel → "Environment Variables" section
- **Format**: JSON object
- **Usage**: `{env.variable_name}`
- **Example**:

  ```json
  {
    "api_key": "my-secret-key",
    "api_version": "v1",
    "base_path": "/api/v1"
  }
  ```

- **Editable**: YES - Users can edit in Config Panel
- **Persisted**: YES - Saved automatically with other settings

### 2. ✅ User Authentication Variables
- **Prefix**: `user_auth`

- **Usage**: `{user_auth.field_name}`
- **Nested Fields**: YES - Supports all user fields
- **Examples**:
  - `{user_auth._id}` - User ID
  - `{user_auth.phone}` - User phone number
  - `{user_auth.token}` - User token (uses `get_token()` method)
  - `{user_auth.first_name}` - First name
  - `{user_auth.last_name}` - Last name
  - `{user_auth.x_token}` - X-Token field
  - Any field from `extra_data` dictionary

### 3. ✅ Variable Resolution in All Places

#### ✅ Path

- Variables work in path strings
- Example: `/api/users/{user_auth._id}/posts`
- URL params are resolved AFTER variables (so variables work in URL param values)

#### ✅ Headers
- Variables work in header values
- Example: `{"X-User-ID": "{user_auth._id}", "X-API-Key": "{env.api_key}"}`

- Works in both Global Headers and tab-specific headers

#### ✅ Query Parameters
- Variables work in query param values
- Example: `?userId={user_auth._id}&apiKey={env.api_key}`

#### ✅ URL Parameters (Path Parameters)
- Variables work in URL param values
- Example: Path `/api/users/{userId}` with URL param `userId={user_auth._id}`

- Resolution order:
  1. Variables in URL param values are resolved first
  2. Then URL params are replaced in the path

#### ✅ Body (JSON/Raw)
- Variables work in JSON body values
- Example:

```json
  {
    "userId": "{user_auth._id}",
    "userPhone": "{user_auth.phone}",
    "apiKey": "{env.api_key}"
}
```

#### ✅ Body (Form-data)

- Variables work in form-data field values
- Example: Key `userId`, Value `{user_auth._id}`

#### ✅ Body (URL-encoded)
- Variables work in URL-encoded field values
- Example: Key `userId`, Value `{user_auth._id}`

## How It Works

### Resolution Flow

1. **Environment Variables** are loaded from Config Panel
2. **Endpoint is created** with raw values (may contain variables)
3. **For each user** in concurrent tests:
   - Variables in **path_params** are resolved first
   - Variables in **path** are resolved
   - URL params are replaced in path (using resolved values)
   - Variables in **headers** are resolved
   - Variables in **query_params** are resolved
   - Variables in **body** are resolved (recursively for nested objects/arrays)
4. **Request is made** with all variables resolved

### Variable Resolution Order

```
1. Resolve variables in path_params (URL params)
2. Resolve variables in path
3. Replace {key} in path with resolved path_params
4. Resolve variables in headers
5. Resolve variables in query_params
6. Resolve variables in body (recursively)
```

## Examples

### Example 1: Using Environment Variables

**Config Panel → Environment Variables:**

```json
{
  "api_key": "secret123",
  "api_version": "v2"
}
```

**API Testing Tab → Headers:**

```json
{
  "X-API-Key": "{env.api_key}",
  "X-API-Version": "{env.api_version}"
}
```

**Result**: Headers will have `X-API-Key: secret123` and `X-API-Version: v2`

### Example 2: Using User Authentication Variables

**Path:**

```
/api/users/{user_auth._id}/profile
```

**Query Params:**

```
userId={user_auth._id}&phone={user_auth.phone}
```

**Body (JSON):**

```json
{
  "userId": "{user_auth._id}",
  "userName": "{user_auth.first_name} {user_auth.last_name}",
  "userPhone": "{user_auth.phone}"
}
```

**Result**: Each user's actual data is used in the request

### Example 3: Combined Usage

**Config Panel → Environment Variables:**

```json
{
  "api_key": "my-key",
  "base_path": "/api/v1"
}
```

**Path:**

```
{env.base_path}/users/{user_auth._id}
```

**Headers:**

```json
{
  "Authorization": "Bearer {env.api_key}",
  "X-User-ID": "{user_auth._id}",
  "X-User-Phone": "{user_auth.phone}"
}
```

**Result**:
- Path: `/api/v1/users/694508e848cfaa721deb3a6e`

- Headers include actual API key and user-specific values

### Example 4: URL Parameters with Variables

**Path:**

```
/api/users/{userId}/posts/{postId}
```

**URL Params:**
- Key: `userId`, Value: `{user_auth._id}`
- Key: `postId`, Value: `123`

**Result**:
- Variables in URL param values are resolved first
- Then path becomes: `/api/users/694508e848cfaa721deb3a6e/posts/123`

## Technical Details

### Variable Pattern

- Pattern: `{prefix.field_name}`
- Supported prefixes:
  - `env` - Environment variables
  - `user_auth` - User authentication data

### Resolution Behavior
- **Unresolved variables**: Remain as-is (no error thrown)
- **Nested objects**: Recursively resolved
- **Arrays**: Each item is resolved
- **Type preservation**: Non-string values are preserved (numbers, booleans, etc.)

### User Field Access
- Direct attributes: `{user_auth._id}`, `{user_auth.phone}`

- Special handling: `{user_auth.token}` uses `user.get_token()` method
- Extra data: Any field in `user.extra_data` is accessible

## Testing Checklist

✅ Environment variables editable in Config Panel
✅ Environment variables saved/loaded correctly
✅ Variables work in path
✅ Variables work in headers
✅ Variables work in query params
✅ Variables work in URL params (path params)
✅ Variables work in JSON body
✅ Variables work in form-data body
✅ Variables work in URL-encoded body
✅ Variables work in raw body
✅ Nested user fields accessible (`{user_auth._id}`, `{user_auth.phone}`, etc.)
✅ Multiple variables in same string work
✅ Variables in nested JSON objects work
✅ Variables in arrays work
✅ Unresolved variables remain as-is (no errors)

## Summary

The variable system is **fully implemented** and works in **all required places**:

- ✅ Environment variables (editable in Config Panel)
- ✅ User authentication variables (nested fields supported)
- ✅ All request components (path, headers, query params, URL params, body)

The system is ready for use! 🎉
