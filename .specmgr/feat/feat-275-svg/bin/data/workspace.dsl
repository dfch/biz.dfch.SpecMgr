/* feat-275-svg spike input: a small C4 model, exported by bin/050-125-00-generate-c4-plantuml-corpus.sh */
workspace "specmgr spike" "A small C4 model used to produce real SVG exports for the feat-275-svg spike." {
    model {
        author = person "Author" "Writes and maintains specification artifacts."
        agent = person "Coding agent" "Reads and writes artifacts through MCP tools."
        editor = softwareSystem "Diagram tool" "PlantUML, Structurizr or an SVG editor that produces images." "External"
        specmgr = softwareSystem "specmgr" "Artifact manager for system specifications." {
            cli = container "CLI" "Lint, docs and diagram commands." "Python, Typer"
            server = container "MCP server" "Tools, resources and prompts per document type." "Python, MCP SDK" {
                svgDomain = component "svg domain" "Parses, validates and adopts SVG images." "Python"
                generic = component "Generic tools" "update, edit, set_status, delete, validate." "Python"
                cache = component "Document cache" "Content-hash validated read cache." "Python"
            }
            docs = container "Document store" "Sharded files under docs/<type>/<lang>/<shard>/." "File system" "Database"
        }
        author -> editor "Draws an image with"
        editor -> docs "Writes an SVG file to"
        author -> cli "Runs"
        agent -> server "Calls tools of"
        cli -> docs "Reads"
        server -> docs "Reads and writes"
        generic -> svgDomain "Dispatches type svg to"
        svgDomain -> cache "Reads through"
        svgDomain -> docs "Reads and writes"
    }
    views {
        systemContext specmgr "Context" {
            include *
            autoLayout lr
        }
        container specmgr "Containers" {
            include *
            autoLayout lr
        }
        component server "Components" {
            include *
            autoLayout tb
        }
        dynamic specmgr "Adopt" "Adopting an SVG file" {
            agent -> server "adopt_svg(path)"
            server -> docs "write block, store file"
            autoLayout lr
        }
        styles {
            element "Person" {
                shape Person
                background #08427b
                color #ffffff
            }
            element "Software System" {
                background #1168bd
                color #ffffff
            }
            element "External" {
                background #999999
            }
            element "Database" {
                shape Cylinder
            }
        }
    }
}
