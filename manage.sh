#!/bin/bash

# Script de gestion du benchmark NoSQL avec Docker Compose
set -e

PROJECT_NAME="nosql-benchmark"

# Couleurs
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_info() { echo -e "${BLUE}ℹ ${1}${NC}"; }
print_success() { echo -e "${GREEN}✓ ${1}${NC}"; }
print_error() { echo -e "${RED}✗ ${1}${NC}"; }
print_warning() { echo -e "${YELLOW}⚠ ${1}${NC}"; }

show_usage() {
    echo "=========================================="
    echo "  Gestion du Benchmark NoSQL"
    echo "=========================================="
    echo ""
    echo "Commandes:"
    echo "  ./manage.sh start     - Démarrer tous les services"
    echo "  ./manage.sh stop      - Arrêter tous les services"
    echo "  ./manage.sh restart   - Redémarrer tous les services"
    echo "  ./manage.sh status    - Afficher le statut"
    echo "  ./manage.sh logs      - Afficher les logs"
    echo "  ./manage.sh clean     - Arrêter et supprimer"
    echo ""
}

start_services() {
    print_info "Démarrage des services NoSQL..."
    docker-compose -p "$PROJECT_NAME" up -d
    sleep 5
    print_success "Services démarrés !"
    docker-compose -p "$PROJECT_NAME" ps
    echo ""
    echo "Accès aux services:"
    echo "  MongoDB   : mongodb://localhost:27018/"
    echo "  ArangoDB  : http://localhost:8529/"
    echo "  RavenDB   : http://localhost:8081/"
}

stop_services() {
    print_info "Arrêt des services NoSQL..."
    docker-compose -p "$PROJECT_NAME" down
    print_success "Services arrêtés !"
}

restart_services() {
    print_warning "Redémarrage des services..."
    stop_services
    sleep 2
    start_services
}

show_status() {
    print_info "Statut des services:"
    docker-compose -p "$PROJECT_NAME" ps
}

show_logs() {
    print_info "Logs des services (Ctrl+C pour quitter):"
    docker-compose -p "$PROJECT_NAME" logs -f
}

clean_services() {
    print_warning "Suppression de tous les conteneurs et volumes..."
    read -p "Êtes-vous sûr ? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker-compose -p "$PROJECT_NAME" down -v
        print_success "Services et données supprimés !"
    else
        print_info "Annulation."
    fi
}

if [ $# -eq 0 ]; then
    show_usage
    exit 0
fi

case "$1" in
    start) start_services ;;
    stop) stop_services ;;
    restart) restart_services ;;
    status) show_status ;;
    logs) show_logs ;;
    clean) clean_services ;;
    *) print_error "Commande inconnue: $1"; show_usage; exit 1 ;;
esac
