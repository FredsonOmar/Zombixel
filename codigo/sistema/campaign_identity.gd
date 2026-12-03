extends RefCounted
## Identifier and stored reconnect credential formats shared by campaign and transport.

static func is_hex(value: Variant, length: int) -> bool:
	if not value is String or value.length() != length:
		return false
	for character in value:
		if not character in "0123456789abcdef":
			return false
	return true

static func credential_data_valid(data: Variant) -> bool:
	if not data is Dictionary or data.size() > 1024:
		return false
	for endpoint in data:
		if not endpoint is String or endpoint.length() > 256:
			return false
		var split: int = endpoint.rfind(":")
		var address: String = endpoint.substr(0, split) if split > 0 else ""
		var port: String = endpoint.substr(split + 1)
		var record: Variant = data[endpoint]
		if not address.is_valid_ip_address() or not port.is_valid_int():
			return false
		var number: int = port.to_int()
		if str(number) != port or number < 1 or number > 65535:
			return false
		if not record is Dictionary or record.size() != 2:
			return false
		if not is_hex(record.get("identity"), 32) or not is_hex(record.get("token"), 64):
			return false
	return true
