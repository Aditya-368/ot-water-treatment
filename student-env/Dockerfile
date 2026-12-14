FROM kalilinux/kali-rolling:latest

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    nmap \
    netcat-traditional \
    curl \
    wget \
    python3 \
    python3-pip \
    openssh-server \
    libcap2-bin \
    iputils-ping \
    net-tools \
    && rm -rf /var/lib/apt/lists/*

# Pin pymodbus to the same version the PLC/SCADA run, so the client `device_id=`
# API in the helper scripts and grader always matches the server.
RUN pip3 install "pymodbus==3.11.3" requests --break-system-packages

# The browser reaches this workstation only through the authenticated backend
# WebSocket bridge.  A dedicated learner account keeps the exercise shell
# separate from the container's root account.
RUN useradd --create-home --shell /bin/bash student \
    && mkdir -p /run/sshd \
    && printf '%s\n' \
      'PermitRootLogin no' \
      'PasswordAuthentication yes' \
      'KbdInteractiveAuthentication no' \
      'UsePAM no' \
      'X11Forwarding no' \
      'AllowUsers student' \
      >> /etc/ssh/sshd_config

# Let learners perform the raw-socket scans this lab requires without turning
# their interactive account into an unrestricted root shell.
RUN setcap cap_net_raw+ep /usr/lib/nmap/nmap

# Student helper scripts
COPY tools/ /opt/tools/
RUN chmod +x /opt/tools/scripts/*.py 2>/dev/null || true
# Historical docs reference /tools/scripts; keep a compatibility symlink so both
# /tools/scripts/... and /opt/tools/scripts/... resolve.
RUN ln -sfn /opt/tools /tools

# Shell customization
COPY aquashield.sh /etc/profile.d/aquashield.sh
RUN chmod 0644 /etc/profile.d/aquashield.sh
RUN printf '%s\n' \
      '[ -f /etc/profile.d/ot-water-runtime.sh ] && . /etc/profile.d/ot-water-runtime.sh' \
      'source /etc/profile.d/aquashield.sh' \
    >> /home/student/.bashrc \
    && chown student:student /home/student/.bashrc

COPY entrypoint.sh /usr/local/bin/ot-water-student-entrypoint
RUN chmod 0755 /usr/local/bin/ot-water-student-entrypoint

EXPOSE 22

CMD ["/usr/local/bin/ot-water-student-entrypoint"]
