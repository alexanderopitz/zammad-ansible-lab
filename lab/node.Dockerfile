# A simulated server: Debian or Ubuntu with systemd and SSH. Ansible installs the rest.
ARG LAB_OS=ubuntu:24.04
FROM ${LAB_OS}
RUN apt-get update \
  && apt-get install -y --no-install-recommends systemd systemd-sysv dbus openssh-server sudo python3 ca-certificates \
  && rm -rf /var/lib/apt/lists/* \
  && useradd --create-home --shell /bin/bash ansible \
  && echo 'ansible ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/ansible \
  && printf 'PasswordAuthentication no\nAuthorizedKeysFile /keys/lab.pub\n' > /etc/ssh/sshd_config.d/lab.conf \
  && systemctl enable ssh
STOPSIGNAL SIGRTMIN+3
CMD ["/sbin/init"]
