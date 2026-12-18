import logging
import os
import socket
from pathlib import Path
from typing import Union

from asyncua import Client, ua
from asyncua.crypto.cert_gen import setup_self_signed_certificate
from asyncua.crypto.security_policies import (
    SecurityPolicyAes128Sha256RsaOaep,
    SecurityPolicyAes256Sha256RsaPss,
    SecurityPolicyBasic256Sha256,
)
from cryptography.x509.oid import ExtendedKeyUsageOID

_logger = logging.getLogger(__name__)


def _get_cert_dir() -> Path:
    """
    Directory for the client certificate and private key.
    Uses UAVIEW_CERT_DIR if set, otherwise ~/.uaview/certs (writable even when the app is installed read-only).
    """
    env_dir = os.environ.get("UAVIEW_CERT_DIR")
    return Path(env_dir) if env_dir else Path.home() / ".uaview" / "certs"


async def _generate_certificate(private_key: Path, certificate: Path, client_app_uri: str, hostname: str) -> None:
    """
    Generate a basic self-signed certificate if needed.
    """
    try:
        cert_dir = certificate.parent
        cert_dir.mkdir(parents=True, exist_ok=True)
        _logger.info(
            f"[client_config] Generating self-signed certificate at {certificate} for {hostname} with app URI {client_app_uri}"
        )
        await setup_self_signed_certificate(
            private_key,
            certificate,
            client_app_uri,
            hostname,
            [ExtendedKeyUsageOID.CLIENT_AUTH],
            {
                "countryName": "AT",
                "stateOrProvinceName": "Vorarlberg",
                "localityName": "RW",
                "organizationName": "HMA",
            },
        )
    except Exception as e:
        _logger.error(f"[client_config] Error generating certificate: {e}")
        raise


def _get_security_policy(security_policy: str) -> Union[dict, None]:
    """
    Get the security policy object for a given policy name.
    Args:
        security_policy (str): The name of the security policy.
    Returns:
        Union[dict, None]: The security policy object if the policy name is valid, otherwise `None`.
    """
    sec_policy_dict = {
        "basic256sha256": SecurityPolicyBasic256Sha256,
        "aes128sha256rsaoaep": SecurityPolicyAes128Sha256RsaOaep,
        "aes256sha256rsapss": SecurityPolicyAes256Sha256RsaPss,
    }
    if security_policy is not None and security_policy.lower() in sec_policy_dict.keys():
        _logger.info(f"[client_config] Using security policy: {security_policy}")
        return sec_policy_dict.get(security_policy.lower())
    else:
        _logger.warning(f"[client_config] Unknown or missing security policy: {security_policy}")
        return None


def _get_security_mode(mode: str) -> Union[dict, None]:
    """
    Get the security mode object for a given mode name.
    Args:
        mode (str): The security mode name.
    Returns:
        Union[dict, None]: The security mode object if the mode is valid, otherwise `None`.
    """
    sec_mode_dict = {
        "none": ua.MessageSecurityMode.None_,
        "sign": ua.MessageSecurityMode.Sign,
        "signandencrypt": ua.MessageSecurityMode.SignAndEncrypt,
    }
    # set message security mode
    if mode is not None and mode.lower() in sec_mode_dict.keys():
        _logger.info(f"[client_config] Setting security mode to {mode.lower()}")
        return sec_mode_dict.get(mode.lower())
    else:
        _logger.warning(f"[client_config] Unknown or missing security mode: {mode}")
        return None


async def _get_authentication(auth_method: str, credentials: dict, client_app_uri: str, use_security: bool) -> dict:
    """
    Generates the authentication object based on the provided authentication method and credentials.
    Handles certificate management robustly.
    Args:
        auth_method (str): The authentication method to use ("anonymous" or "username").
        credentials (dict): The user credentials, including username and password.
        client_app_uri (str): The URI of the client application.
        use_security (bool): Whether a security policy/mode is in use, which requires a client certificate.
    Returns:
        dict: The authentication object, containing the user, password, private key, and certificate.
    """
    auth_object = {"user": "", "password": ""}
    hostname = socket.gethostname()
    # The directory is only created (in _generate_certificate) when security is actually used
    certs_dir = _get_cert_dir()
    auth_object["private_key"] = (certs_dir / f"{hostname}_private_key.pem").resolve()
    auth_object["cert"] = (certs_dir / f"{hostname}_certificate").resolve()
    try:
        if auth_method.lower() == "username":
            _logger.info(f"[client_config] Using username authentication for user: {credentials['user']}")
            auth_object["user"] = credentials["user"]
            auth_object["password"] = credentials["password"]
        else:
            _logger.info("[client_config] Using anonymous authentication.")

        # A client certificate is required whenever security is enabled, regardless of the auth method
        if use_security:
            # delete old certificate if it exists
            if auth_object["cert"].is_file():
                try:
                    auth_object["cert"].unlink()
                    _logger.info(f"[client_config] Deleted old certificate at {auth_object['cert']}")
                except Exception as e:
                    _logger.error(f"[client_config] Error deleting old certificate: {e}")
            # generate new certificate
            await _generate_certificate(
                private_key=auth_object["private_key"],
                certificate=auth_object["cert"],
                hostname=hostname,
                client_app_uri=client_app_uri,
            )
        return auth_object
    except Exception as e:
        _logger.error(f"[client_config] Error in authentication setup: {e}")
        raise


async def configure_opc_client(opc_client: Client, opc_config: dict) -> None:
    """
    Configures an OPC UA client with the provided configuration.
    Args:
        opc_client (OpcUaClient): The OPC UA client to configure.
        opc_config (dict): The configuration for the OPC UA client, including authentication method, security policy, and security mode.
    Returns:
        None
    """
    _logger.info("[client_config] Entered configure_opc_client.")

    # OPC client configuration
    _logger.info("[client_config] Configuring OPC client object properties.")
    opc_client.name = "uaview_client"
    opc_client.description = "uaView OPC-UA terminal client"
    opc_client.product_uri = "urn:uaview:opcclient"
    opc_client.application_uri = "urn:uaview:client:1"
    credentials = {
        # settings.json uses "user_name"; accept "username" as a fallback. Empty string if missing.
        "user": opc_config.get("user_name") or opc_config.get("username") or "",
        "password": opc_config.get("password", ""),
    }
    _logger.info(
        f"[client_config] Credentials: user={credentials['user']}, password={'***' if credentials['password'] else ''}"
    )

    # Set authentication method
    if credentials["user"]:  # if username is non-empty
        opc_config["auth_method"] = "username"
    else:
        opc_config["auth_method"] = "anonymous"
    _logger.info(f"[client_config] Authentication method: {opc_config['auth_method']}")
    # get security policy
    security_policy = _get_security_policy(opc_config.get("security_policy", None))
    security_mode = _get_security_mode(opc_config.get("security_mode", None))
    # MessageSecurityMode.None_ is a truthy enum value, so check for it explicitly
    use_security = security_policy is not None and security_mode not in (None, ua.MessageSecurityMode.None_)
    authentication = await _get_authentication(
        auth_method=opc_config["auth_method"],
        credentials=credentials,
        client_app_uri=opc_client.application_uri,
        use_security=use_security,
    )
    _logger.info(f"[client_config] Security policy: {security_policy}, Security mode: {security_mode}")
    if not use_security:
        _logger.warning(
            "[client_config] Security policy and/or security mode not set. No security will be set on OPC client."
        )
    else:
        _logger.info(f"[client_config] Setting security on OPC client with cert: {authentication['cert']}")
        await opc_client.set_security(
            policy=security_policy,
            certificate=str(authentication["cert"]),
            private_key=str(authentication["private_key"]),
            mode=security_mode,
        )
    if authentication["user"]:
        _logger.info("[client_config] Setting user and password on OPC client.")
        opc_client.set_user(authentication["user"])
        opc_client.set_password(authentication["password"])
    _logger.info("[client_config] Exiting configure_opc_client.")
