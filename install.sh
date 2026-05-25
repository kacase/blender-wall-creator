#!/bin/bash

# Blender Wall Creator - Installation Script for macOS
# This script installs the Wall Creator addon to Blender 4.4

set -e  # Exit on error

echo "🔧 Blender Wall Creator - Installation Script"
echo "=============================================="
echo ""

# Get the script's directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
ADDON_NAME="blender_wall_creator"

# Blender addon directory for macOS
BLENDER_ADDONS_DIR="$HOME/Library/Application Support/Blender/4.4/scripts/addons"

echo "📂 Source: $SCRIPT_DIR"
echo "📂 Target: $BLENDER_ADDONS_DIR"
echo ""

# Check if Blender 4.4 is installed
if [ ! -d "$HOME/Library/Application Support/Blender/4.4" ]; then
    echo "⚠️  Warning: Blender 4.4 configuration directory not found."
    echo "   Expected location: $HOME/Library/Application Support/Blender/4.4"
    echo ""
    echo "   This could mean:"
    echo "   1. Blender 4.4 is not installed"
    echo "   2. Blender 4.4 has not been run yet (run it once to create config)"
    echo ""
    read -p "   Do you want to continue anyway? (y/n) " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "❌ Installation cancelled."
        exit 1
    fi
fi

# Create addons directory if it doesn't exist
echo "📁 Creating addons directory if needed..."
mkdir -p "$BLENDER_ADDONS_DIR"

# Remove existing installation if present
if [ -d "$BLENDER_ADDONS_DIR/$ADDON_NAME" ]; then
    echo "🗑️  Removing existing installation..."
    rm -rf "$BLENDER_ADDONS_DIR/$ADDON_NAME"
fi

# Copy addon to Blender addons directory
echo "📦 Installing addon..."
cp -r "$SCRIPT_DIR" "$BLENDER_ADDONS_DIR/$ADDON_NAME"

# Remove the install script from the installed version
rm -f "$BLENDER_ADDONS_DIR/$ADDON_NAME/install.sh"

echo ""
echo "✅ Installation complete!"
echo ""
echo "📋 Next steps:"
echo "   1. Open Blender 4.4"
echo "   2. Go to Edit → Preferences → Add-ons"
echo "   3. Search for 'Wall Creator'"
echo "   4. Enable the addon by checking the box"
echo "   5. Press 'N' in the 3D viewport to open the sidebar"
echo "   6. Look for the 'Wall Creator' tab"
echo ""
echo "🎉 Happy wall building!"
echo ""
